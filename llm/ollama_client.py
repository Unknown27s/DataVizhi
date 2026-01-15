"""
Ollama LLM Client for DataAADHAR
Handles communication with local Ollama server for generating insights
Includes error handling, retry logic, streaming support, and model validation
"""

import requests
import json
import time
import logging
from typing import Optional, List, Generator, Dict
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import (
    OLLAMA_HOST,
    OLLAMA_ENDPOINT,
    OLLAMA_TAGS_ENDPOINT,
    OLLAMA_MODEL_DEFAULT,
    OLLAMA_MODEL_FALLBACK_CHAIN,
    OLLAMA_TEMPERATURE,
    OLLAMA_TIMEOUT,
    OLLAMA_RETRY_ATTEMPTS,
    OLLAMA_RETRY_DELAY,
    OLLAMA_STREAM,
)

from llm.exceptions import (
    OllamaException,
    OllamaConnectionError,
    OllamaTimeoutError,
    ModelNotFoundError,
    InvalidResponseError,
    OllamaServerError,
)

# Set up logging
logger = logging.getLogger(__name__)


class OllamaClient:
    """
    Client for interacting with Ollama LLM server
    
    Features:
    - Environment variable configuration
    - Connection health checks
    - Model validation and fallback chain
    - Exponential backoff retry logic
    - Streaming support for long responses
    - Comprehensive error handling
    """
    
    def __init__(self, host: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize Ollama client
        
        Args:
            host: Ollama server URL (defaults to config or env var)
            model: Model name to use (defaults to config or env var)
        """
        import os
        from dotenv import load_dotenv
        
        # Load environment variables from .env file
        load_dotenv()
        
        self.host = host or os.getenv('OLLAMA_HOST', OLLAMA_HOST)
        self.model = model or os.getenv('OLLAMA_MODEL', OLLAMA_MODEL_DEFAULT)
        self.temperature = float(os.getenv('OLLAMA_TEMPERATURE', OLLAMA_TEMPERATURE))
        self.timeout = int(os.getenv('OLLAMA_TIMEOUT', OLLAMA_TIMEOUT))
        self.retry_attempts = int(os.getenv('OLLAMA_RETRY_ATTEMPTS', OLLAMA_RETRY_ATTEMPTS))
        self.retry_delay = int(os.getenv('OLLAMA_RETRY_DELAY', OLLAMA_RETRY_DELAY))
        self.stream = os.getenv('OLLAMA_STREAM', str(OLLAMA_STREAM)).lower() == 'true'
        
        self.endpoint = f"{self.host}/api/generate"
        self.tags_endpoint = f"{self.host}/api/tags"
        
        # Create session with retry strategy
        self.session = self._create_session_with_retries()
        
        logger.info(f"Ollama client initialized: {self.host}, model: {self.model}")
    
    def _create_session_with_retries(self) -> requests.Session:
        """Create requests session with exponential backoff retry strategy"""
        session = requests.Session()
        
        # Configure retry strategy for transient failures
        retry_strategy = Retry(
            total=self.retry_attempts,
            backoff_factor=1,  # Exponential backoff: {backoff factor} * (2 ** ({number of total retries} - 1))
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["POST", "GET"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    def verify_connection(self) -> bool:
        """
        Verify Ollama server is running and accessible
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            response = self.session.get(
                self.tags_endpoint,
                timeout=5  # Quick timeout for health check
            )
            response.raise_for_status()
            logger.info(f"[OK] Ollama server is running at {self.host}")
            return True
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Cannot connect to Ollama at {self.host}: {e}")
            return False
        except requests.exceptions.Timeout:
            logger.error(f"Ollama server at {self.host} is not responding (timeout)")
            return False
        except Exception as e:
            logger.error(f"Error checking Ollama connection: {e}")
            return False
    
    def get_available_models(self) -> List[str]:
        """
        Query Ollama for available models
        
        Returns:
            List[str]: Names of available models
            
        Raises:
            OllamaConnectionError: If cannot connect to Ollama
        """
        try:
            response = self.session.get(
                self.tags_endpoint,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            data = response.json()
            models = [model['name'].split(':')[0] for model in data.get('models', [])]
            logger.info(f"Available models: {models}")
            
            return models
        except requests.exceptions.ConnectionError as e:
            raise OllamaConnectionError(self.host, str(e))
        except Exception as e:
            logger.error(f"Error fetching available models: {e}")
            return []
    
    def select_best_model(self) -> str:
        """
        Select best available model using fallback chain
        
        Returns:
            str: Selected model name
            
        Raises:
            ModelNotFoundError: If no models from fallback chain are available
        """
        available_models = self.get_available_models()
        
        if not available_models:
            logger.warning("Could not fetch available models")
            return self.model
        
        # Try each model in fallback chain
        for model_candidate in OLLAMA_MODEL_FALLBACK_CHAIN:
            # Check if model is available (might have version tag)
            if any(model_candidate in m for m in available_models):
                logger.info(f"Selected model: {model_candidate}")
                return model_candidate
        
        # If none from fallback chain found, raise error
        raise ModelNotFoundError(
            self.model,
            available_models=available_models
        )
    
    def generate(self, prompt: str, model: Optional[str] = None) -> str:
        """
        Simple generation method for direct prompts
        
        Args:
            prompt: Text prompt to send to LLM
            model: Model to use (defaults to self.model)
            
        Returns:
            str: Generated text response
        """
        model = model or self.model
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature
            }
        }
        
        try:
            response = self.session.post(
                self.endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            return result.get("response", "").strip()
        except Exception as e:
            logger.error(f"Generation error: {e}")
            return f"Error: {str(e)}"
    
    def name_clusters(self, cluster_stats: List[dict]) -> Dict[int, str]:
        """
        Generate meaningful names for clusters using AI
        
        Args:
            cluster_stats: List of cluster statistics with centroids
            
        Returns:
            Dict[int, str]: Mapping of cluster ID to name
        """
        cluster_names = {}
        
        for stat in cluster_stats:
            cluster_id = stat['cluster']
            size = stat['size']
            size_pct = stat['size_pct']
            centroid = stat['centroid']
            
            # Format centroid values nicely with feature names
            features_list = []
            for k, v in list(centroid.items())[:6]:
                # Make feature names more readable
                readable_name = k.replace('_', ' ').title()
                features_list.append(f"{readable_name}={v:.2f}")
            
            features_str = ", ".join(features_list)
            
            # Create a more detailed prompt for better naming
            prompt = f"""You are a senior data scientist specializing in demographic and policy analysis.
Analyze this data segment and assign it a formal, descriptive classification.

SEGMENT CHARACTERISTICS:
- Population Size: {size:,} records ({size_pct})
- Statistical Profile: {features_str}

REQUIREMENTS:
1. Classification must be 2-4 words maximum
2. Must use formal, analytical terminology (not colloquial)
3. Must accurately describe the segment's defining characteristics
4. Examples: "High-Income Professional Group", "Rural Seasonal Workers", "First-Time Registrants", "Inactive Cardholders"
5. Suitable for government policy documentation and statistical reports

Respond with ONLY the classification name, nothing else."""
            
            try:
                name = self.generate(prompt).strip()
                # Clean up the response
                name = name.split('\n')[0].strip()  # Take first line only
                name = name.replace("Name:", "").replace("**", "").replace("*", "").strip()
                
                # Ensure reasonable length
                if len(name) > 35:
                    name = name[:35].rsplit(' ', 1)[0]  # Trim to last complete word
                
                if name and len(name) > 2:
                    cluster_names[cluster_id] = name
                    logger.info(f"Named cluster {cluster_id}: {name}")
                else:
                    cluster_names[cluster_id] = f"Cluster {cluster_id}"
            except Exception as e:
                logger.warning(f"Could not name cluster {cluster_id}: {e}")
                cluster_names[cluster_id] = f"Cluster {cluster_id}"
        
        return cluster_names
    
    def analyze_data_summary(self, analysis_summary: dict) -> str:
        """
        Generate comprehensive AI insights from analysis summary
        
        Args:
            analysis_summary: Dictionary with 'trends', 'anomalies', 'clusters', 'forecasts'
            
        Returns:
            str: Formatted AI insight report
        """
        # Build context with better formatting
        trends_text = "\n".join(['- ' + t for t in analysis_summary.get('trends', ['No trends detected'])])
        anomalies_text = "\n".join(['- ' + a for a in analysis_summary.get('anomalies', ['No anomalies detected'])])
        clusters_text = "\n".join(['- ' + c for c in analysis_summary.get('clusters', ['No clusters identified'])])
        forecasts_text = "\n".join(['- ' + f for f in analysis_summary.get('forecasts', ['No forecasts available'])])
        
        context = f"""
DATA ANALYSIS RESULTS
{'='*60}

TRENDS & GROWTH PATTERNS:
{trends_text}

ANOMALIES & DATA QUALITY ISSUES:
{anomalies_text}

CUSTOMER SEGMENTS & PATTERNS:
{clusters_text}

FORECASTS & PREDICTIONS:
{forecasts_text}
"""
        
        # Improved prompt for formal analytical report
        prompt = f"""{context}

You are a senior data scientist and policy analytics expert working on large-scale government demographic datasets (such as UIDAI Aadhaar data).
Your task is to generate a formal, analytical AI report based strictly on the results of statistical models, anomaly detection, clustering, and trend analysis.
Avoid marketing language. Use objective, evidence-based explanations.
Explain not only WHAT was found, but WHY it likely occurred and WHAT it leads to.

## EXECUTIVE SUMMARY
Provide 2-3 sentences synthesizing the most significant findings from the statistical analysis.
Focus on implications for policy and demographic understanding.

## STATISTICAL FINDINGS
List 3-5 key findings with specific reference to actual numbers, percentages, and statistical measures.
Each finding must include: (1) What was observed, (2) Why this pattern likely emerged, (3) What implications this has.

## DATA QUALITY & ANOMALIES
Identify 2-3 anomalies or data quality issues detected. For each:
- Describe the anomaly with quantitative details
- Explain possible root causes (systematic, temporal, or demographic)
- Indicate impact on data reliability and interpretation

## DEMOGRAPHIC SEGMENTS & COHORT ANALYSIS
Describe identified population segments with analytical precision:
- Segment characteristics and distinguishing features
- Relative population size and distribution
- Behavioral or statistical patterns within each cohort
- Why these segments matter for policy or resource allocation

## TREND ANALYSIS & TEMPORAL PATTERNS
Discuss identified trends:
- Direction and magnitude of change
- Temporal factors influencing the trend
- Forecasted trajectory and confidence level
- Potential drivers and underlying mechanisms

## POLICY IMPLICATIONS & RECOMMENDATIONS
Provide 3-5 evidence-based recommendations that follow logically from the findings:
- State the recommendation clearly
- Cite the specific findings supporting it
- Explain the expected benefit or outcome
- Identify potential constraints or considerations

## SUGGESTED NEXT ANALYTICAL STEPS
Recommend 2-3 specific analyses or data investigations that should follow to:
- Validate or deepen current findings
- Address identified data quality issues
- Investigate anomalies further
- Stratify analysis by additional demographic factors

Format your response with clear headings and bullet points.
Maintain objective, formal tone throughout.
Support all claims with reference to the data presented."""
        
        try:
            insight = self.generate(prompt)
            return self._format_insight_response(insight)
        except Exception as e:
            logger.error(f"Error generating insight: {e}")
            return f"Could not generate insights: {str(e)}"
    
    @staticmethod
    def _format_insight_response(response: str) -> str:
        """Format the AI response for better display in Streamlit"""
        # Remove extra formatting characters but keep markdown
        lines = []
        for line in response.split('\n'):
            # Keep line mostly as-is but clean up extra spaces
            cleaned = line.strip()
            if cleaned:
                lines.append(cleaned)
        
        # Rebuild with proper spacing
        formatted = '\n'.join(lines)
        
        # Ensure proper spacing around headers
        formatted = formatted.replace('\n##', '\n\n##')
        formatted = formatted.replace('##\n', '##\n\n')
        
        return formatted.strip()
    
    def generate_insights(
        self,
        context_data: dict,
        model: Optional[str] = None,
        streaming: Optional[bool] = None
    ) -> str:
        """
        Generate natural language insights from analysis data
        
        Args:
            context_data: Dictionary containing summarized analysis results
            model: Model to use (defaults to self.model)
            streaming: Use streaming output (defaults to self.stream config)
            
        Returns:
            str: Generated insight text
            
        Raises:
            OllamaException: Various Ollama-related errors
        """
        model = model or self.model
        streaming = streaming if streaming is not None else self.stream
        
        prompt = self._construct_prompt(context_data)
        
        try:
            if streaming:
                return self._generate_insights_streaming(prompt, model)
            else:
                return self._generate_insights_blocking(prompt, model)
        except OllamaException:
            raise
        except Exception as e:
            logger.error(f"Unexpected error generating insights: {e}")
            raise OllamaException(f"Error generating insights: {e}")
    
    def _generate_insights_blocking(self, prompt: str, model: str) -> str:
        """
        Generate insights with blocking (wait for full response)
        
        Args:
            prompt: Formatted prompt text
            model: Model name to use
            
        Returns:
            str: Generated response text
        """
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature
            }
        }
        
        try:
            logger.info(f"Generating insights with model '{model}' (blocking mode)")
            response = self.session.post(
                self.endpoint,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            result = response.json()
            
            if "response" not in result:
                raise InvalidResponseError("response", result)
            
            insight = result["response"]
            logger.info(f"[OK] Insights generated successfully ({len(insight)} chars)")
            
            return insight
            
        except requests.exceptions.ConnectionError as e:
            raise OllamaConnectionError(self.host, str(e))
        except requests.exceptions.Timeout:
            raise OllamaTimeoutError(self.timeout)
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                raise ModelNotFoundError(model)
            raise OllamaServerError(e.response.status_code)
        except json.JSONDecodeError as e:
            raise InvalidResponseError("response", {})
    
    def _generate_insights_streaming(self, prompt: str, model: str) -> str:
        """
        Generate insights with streaming (real-time response chunks)
        
        Args:
            prompt: Formatted prompt text
            model: Model name to use
            
        Returns:
            str: Full generated response text
        """
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": self.temperature
            }
        }
        
        full_response = ""
        
        try:
            logger.info(f"Generating insights with model '{model}' (streaming mode)")
            response = self.session.post(
                self.endpoint,
                json=payload,
                timeout=self.timeout,
                stream=True
            )
            response.raise_for_status()
            
            # Stream response chunks
            for chunk in self._stream_response_chunks(response):
                if "response" in chunk:
                    full_response += chunk["response"]
            
            logger.info(f"[OK] Insights generated successfully ({len(full_response)} chars)")
            return full_response
            
        except requests.exceptions.ConnectionError as e:
            raise OllamaConnectionError(self.host, str(e))
        except requests.exceptions.Timeout:
            raise OllamaTimeoutError(self.timeout)
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                raise ModelNotFoundError(model)
            raise OllamaServerError(e.response.status_code)
    
    @staticmethod
    def _stream_response_chunks(response: requests.Response) -> Generator[dict, None, None]:
        """
        Parse streaming response chunks
        
        Args:
            response: Streaming response from requests
            
        Yields:
            dict: Parsed JSON chunk from stream
        """
        for line in response.iter_lines():
            if line:
                try:
                    chunk = json.loads(line)
                    yield chunk
                except json.JSONDecodeError:
                    logger.warning(f"Failed to parse stream chunk: {line}")
                    continue
    
    @staticmethod
    def _construct_prompt(context_data: dict) -> str:
        """
        Construct analysis prompt from context data
        
        Args:
            context_data: Dictionary containing summarized analysis results
            
        Returns:
            str: Formatted prompt for LLM
        """
        prompt = f"""
You are an expert Data Analyst. I will provide you with a summary of statistics derived from a dataset.
Your goal is to explain what is happening, why it might be happening, and suggest future actions.

Analysis Summary:
{json.dumps(context_data, indent=2)}

Please provide a concise, professional report covering:
1. Key Trends & Observations (What is happening?)
2. Potential Anomalies or Concerns (Why is it happening?)
3. Future Implications & Recommendations (What to do next?)

Keep the response clear, factual, and avoid hallucinating data not present in the summary.
"""
        return prompt


# Singleton instance for backward compatibility
_client_instance = None


def initialize_client(host: Optional[str] = None, model: Optional[str] = None) -> OllamaClient:
    """
    Initialize global Ollama client instance
    
    Args:
        host: Ollama server URL
        model: Model name to use
        
    Returns:
        OllamaClient: Initialized client
    """
    global _client_instance
    _client_instance = OllamaClient(host=host, model=model)
    return _client_instance


def get_client() -> OllamaClient:
    """
    Get global Ollama client instance (initializes if needed)
    
    Returns:
        OllamaClient: Client instance
    """
    global _client_instance
    if _client_instance is None:
        _client_instance = OllamaClient()
    return _client_instance


# Backward compatibility function
def generate_insights(context_data: dict, model: Optional[str] = None) -> str:
    """
    Generate insights using global client (backward compatible function)
    
    Args:
        context_data: Dictionary containing summarized analysis results
        model: Model to use (optional)
        
    Returns:
        str: Generated insights or error message
    """
    try:
        client = get_client()
        return client.generate_insights(context_data, model=model)
    except OllamaException as e:
        logger.error(f"Ollama error: {e}")
        return f"Error generating insights: {str(e)}"
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return f"Error generating insights: {str(e)}"
