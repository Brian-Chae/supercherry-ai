"""LLM 클라이언트 서비스 (Google Gemini)

Gemini API를 사용하여 LLM 호출을 처리합니다.
"""
import logging
import json
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
import google.generativeai as genai
from app.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """Google Gemini LLM 서비스"""
    
    def __init__(self, db: Optional[Session] = None):
        """LLM 서비스 초기화
        
        Args:
            db: 데이터베이스 세션 (선택적). 제공되면 DB에서 API Key를 읽어옵니다.
        """
        self.db = db
        self._api_key = None
        self._model_name = None
        self.model = None
        self._initialize()
    
    def _initialize(self):
        """API Key와 모델 초기화"""
        api_key = None
        model_name = settings.GEMINI_MODEL
        
        # DB에서 API Key 읽기 시도
        if self.db:
            try:
                from app.services.system_settings_service import SystemSettingsService
                settings_service = SystemSettingsService(self.db)
                api_key = settings_service.get_gemini_api_key()
                model_name = settings_service.get_gemini_model() or model_name
            except Exception as e:
                logger.warning(f"Failed to read Gemini API key from DB: {e}")
        
        # DB에 없으면 .env에서 읽기
        if not api_key:
            api_key = settings.GEMINI_API_KEY
        
        if not api_key:
            logger.warning("GEMINI_API_KEY가 설정되지 않았습니다. LLM 기능이 비활성화됩니다.")
            self.model = None
        else:
            try:
                genai.configure(api_key=api_key)
                
                # 모델명 검증 (선택적)
                try:
                    available_models = [m.name.split('/')[-1] for m in genai.list_models() 
                                       if 'generateContent' in m.supported_generation_methods]
                    if model_name not in available_models:
                        logger.warning(
                            f"Model '{model_name}' may not be available. "
                            f"Available models include: {', '.join(available_models[:5])}..."
                        )
                except Exception as model_check_error:
                    logger.debug(f"Could not verify model availability: {model_check_error}")
                
                self.model = genai.GenerativeModel(model_name)
                self._api_key = api_key
                self._model_name = model_name
                logger.info(f"Gemini LLM initialized with model: {model_name}")
            except Exception as e:
                error_str = str(e)
                if "404" in error_str:
                    logger.error(f"Model not found (404): {model_name}. Please check the model name.")
                elif "429" in error_str:
                    logger.error("Rate limit exceeded (429) during initialization.")
                elif "401" in error_str or "403" in error_str:
                    logger.error("Authentication failed. Please check your API key.")
                else:
                    logger.error(f"Failed to initialize Gemini model: {e}")
                self.model = None
    
    def update_api_key(self, api_key: str, model_name: Optional[str] = None):
        """API Key 업데이트 (런타임에 변경 가능)"""
        try:
            genai.configure(api_key=api_key)
            model = model_name or self._model_name or settings.GEMINI_MODEL
            self.model = genai.GenerativeModel(model)
            self._api_key = api_key
            self._model_name = model
            logger.info(f"Gemini API key updated, model: {model}")
        except Exception as e:
            logger.error(f"Failed to update Gemini API key: {e}")
            raise
    
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ) -> Optional[str]:
        """LLM 텍스트 생성
        
        Args:
            system_prompt: 시스템 프롬프트
            user_prompt: 사용자 프롬프트
            max_tokens: 최대 토큰 수 (Gemini는 max_output_tokens 사용)
            temperature: 온도 (0.0-1.0, 높을수록 창의적)
        
        Returns:
            생성된 텍스트 또는 None (에러 시)
        """
        if not self.model:
            logger.error("LLM model is not initialized. Please set GEMINI_API_KEY.")
            return None
        
        try:
            # Gemini에서는 시스템 프롬프트를 프롬프트 앞에 추가
            full_prompt = f"{system_prompt}\n\n{user_prompt}"
            
            # max_output_tokens는 최소 256 이상이어야 함 (Gemini 요구사항)
            # 너무 작으면 응답이 생성되지 않을 수 있음
            effective_max_tokens = max(max_tokens, 256)
            
            generation_config = genai.types.GenerationConfig(
                max_output_tokens=effective_max_tokens,
                temperature=temperature
            )
            
            # Safety settings 조정 (금융 분석을 위한)
            # 모든 카테고리를 BLOCK_NONE으로 설정하여 금융 분석이 차단되지 않도록 함
            # 딕셔너리 형식으로 사용 (genai.types.SafetySetting 클래스는 존재하지 않음)
            safety_settings = [
                {
                    "category": genai.types.HarmCategory.HARM_CATEGORY_HARASSMENT,
                    "threshold": genai.types.HarmBlockThreshold.BLOCK_NONE
                },
                {
                    "category": genai.types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                    "threshold": genai.types.HarmBlockThreshold.BLOCK_NONE
                },
                {
                    "category": genai.types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
                    "threshold": genai.types.HarmBlockThreshold.BLOCK_NONE
                },
                {
                    "category": genai.types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
                    "threshold": genai.types.HarmBlockThreshold.BLOCK_NONE
                }
            ]
            
            try:
                response = self.model.generate_content(
                    full_prompt,
                    generation_config=generation_config,
                    safety_settings=safety_settings
                )
            except Exception as api_error:
                error_str = str(api_error)
                if "404" in error_str:
                    logger.error(f"Model not found (404): {self._model_name}. Please check the model name.")
                    raise ValueError(f"Gemini 모델을 찾을 수 없습니다: {self._model_name}")
                elif "429" in error_str:
                    logger.error("Rate limit exceeded (429). Please wait before retrying.")
                    raise ValueError("API 호출 한도가 초과되었습니다. 잠시 후 다시 시도해주세요.")
                elif "401" in error_str or "403" in error_str:
                    logger.error("Authentication failed. Please check your API key.")
                    raise ValueError("API 인증 실패. API 키를 확인해주세요.")
                else:
                    logger.error(f"Gemini API error: {api_error}")
                    raise
            
            # 응답 확인
            if not response.candidates:
                # safety_ratings 확인
                if hasattr(response, 'prompt_feedback') and response.prompt_feedback:
                    if response.prompt_feedback.block_reason:
                        logger.warning(f"Prompt was blocked: {response.prompt_feedback.block_reason}")
                    if response.prompt_feedback.safety_ratings:
                        for rating in response.prompt_feedback.safety_ratings:
                            logger.warning(f"Safety rating: {rating.category} = {rating.probability}")
                logger.warning("No candidates in response")
                return None
            
            candidate = response.candidates[0]
            
            # finish_reason 확인
            # FinishReason enum: STOP=1, MAX_TOKENS=2, SAFETY=3, RECITATION=4, OTHER=5
            finish_reason = candidate.finish_reason
            
            # finish_reason 처리 (enum이므로 value 속성 사용)
            try:
                if finish_reason is None:
                    finish_reason_value = 1  # STOP으로 가정
                    finish_reason_name = "STOP"
                elif isinstance(finish_reason, int):
                    # 이미 정수인 경우
                    finish_reason_value = finish_reason
                    finish_reason_name = f"UNKNOWN_{finish_reason}"
                elif hasattr(finish_reason, 'value'):
                    # enum인 경우 value 속성 사용
                    finish_reason_value = finish_reason.value
                    finish_reason_name = finish_reason.name if hasattr(finish_reason, 'name') else str(finish_reason)
                else:
                    # 기타 경우 정수로 변환 시도
                    finish_reason_value = int(finish_reason)
                    finish_reason_name = str(finish_reason)
            except (ValueError, TypeError, AttributeError) as e:
                logger.debug(f"finish_reason 파싱 실패: {e}, finish_reason={finish_reason}")
                finish_reason_value = 1  # 기본값 (STOP)
                finish_reason_name = str(finish_reason) if finish_reason else "STOP"
            
            if finish_reason_value == 3:  # SAFETY
                # safety_ratings 상세 확인
                if candidate.safety_ratings:
                    for rating in candidate.safety_ratings:
                        logger.warning(f"Safety rating blocked: {rating.category} = {rating.probability}")
                logger.warning("Response was blocked by safety filter")
                return None
            elif finish_reason_value == 4:  # RECITATION
                logger.warning("Response was blocked due to recitation")
                return None
            elif finish_reason_value == 2:  # MAX_TOKENS (토큰 제한 도달)
                logger.debug(f"Response reached max tokens limit: {finish_reason_name}")
                # MAX_TOKENS의 경우 응답이 생성되었을 수도 있고, 생성되지 않았을 수도 있음
                # parts가 비어있으면 응답이 생성되지 않은 것으로 간주
                if not candidate.content or not hasattr(candidate.content, 'parts') or not candidate.content.parts:
                    logger.warning("MAX_TOKENS reached but no content was generated. This may indicate the response was truncated before any content was produced.")
                    # 빈 응답이지만 에러로 처리하지 않고 계속 진행 (일부 내용이 있을 수 있음)
            elif finish_reason_value != 1:  # STOP (1)이 정상
                logger.warning(f"Unexpected finish_reason: {finish_reason_name} ({finish_reason_value})")
            
            # 텍스트 추출 - 여러 방법 시도
            text = None
            
            # 방법 1: response.parts 직접 사용 (MAX_TOKENS 상황에서도 작동)
            try:
                if hasattr(response, 'parts') and response.parts:
                    text_parts = []
                    for part in response.parts:
                        if hasattr(part, 'text') and part.text:
                            text_parts.append(part.text)
                        elif isinstance(part, str):
                            text_parts.append(part)
                    
                    if text_parts:
                        text = "\n".join(text_parts)
                        logger.debug("Text extracted from response.parts")
                        if text.strip():
                            return text.strip()
            except Exception as e:
                logger.debug(f"response.parts 접근 실패: {e}")
            
            # 방법 2: response.text 직접 사용 (일반적인 경우)
            try:
                text = response.text
                if text and text.strip():
                    logger.debug("Text extracted from response.text")
                    return text.strip()
            except (AttributeError, Exception) as e:
                logger.debug(f"response.text 접근 실패: {e}")
            
            # 방법 2: candidate.content.parts 사용
            if not text and candidate.content:
                try:
                    # parts 속성이 있는 경우
                    if hasattr(candidate.content, 'parts') and candidate.content.parts:
                        text_parts = []
                        for part in candidate.content.parts:
                            if hasattr(part, 'text') and part.text:
                                text_parts.append(part.text)
                        
                        if text_parts:
                            text = "\n".join(text_parts)
                            logger.debug("Text extracted from candidate.content.parts")
                        else:
                            logger.warning(f"No text found in content parts. Parts count: {len(candidate.content.parts)}")
                    # parts가 없지만 content 자체가 문자열인 경우
                    elif isinstance(candidate.content, str):
                        text = candidate.content
                        logger.debug("Text extracted from candidate.content (string)")
                    # content가 dict 형태인 경우
                    elif isinstance(candidate.content, dict):
                        # 다양한 키 시도
                        for key in ['text', 'content', 'parts']:
                            if key in candidate.content:
                                if isinstance(candidate.content[key], str):
                                    text = candidate.content[key]
                                    logger.debug(f"Text extracted from candidate.content['{key}']")
                                    break
                                elif isinstance(candidate.content[key], list):
                                    # 리스트인 경우 첫 번째 요소에서 텍스트 추출
                                    for item in candidate.content[key]:
                                        if isinstance(item, dict) and 'text' in item:
                                            text = item['text']
                                            logger.debug(f"Text extracted from candidate.content['{key}'][0]['text']")
                                            break
                                        elif isinstance(item, str):
                                            text = item
                                            logger.debug(f"Text extracted from candidate.content['{key}'][0]")
                                            break
                                    if text:
                                        break
                    else:
                        # content 객체의 속성 확인
                        if hasattr(candidate.content, 'text'):
                            text = candidate.content.text
                            logger.debug("Text extracted from candidate.content.text")
                        elif hasattr(candidate.content, '__dict__'):
                            # 객체의 모든 속성 확인
                            for attr_name in ['text', 'content', 'parts']:
                                if hasattr(candidate.content, attr_name):
                                    attr_value = getattr(candidate.content, attr_name)
                                    if isinstance(attr_value, str) and attr_value.strip():
                                        text = attr_value
                                        logger.debug(f"Text extracted from candidate.content.{attr_name}")
                                        break
                                    elif isinstance(attr_value, list) and attr_value:
                                        # 리스트의 첫 번째 요소 확인
                                        first_item = attr_value[0]
                                        if isinstance(first_item, str):
                                            text = first_item
                                            logger.debug(f"Text extracted from candidate.content.{attr_name}[0]")
                                            break
                                        elif hasattr(first_item, 'text'):
                                            text = first_item.text
                                            logger.debug(f"Text extracted from candidate.content.{attr_name}[0].text")
                                            break
                                    if text:
                                        break
                except Exception as e:
                    logger.warning(f"Failed to extract text from candidate.content: {e}")
                    logger.debug(f"candidate.content type: {type(candidate.content)}")
                    logger.debug(f"candidate.content: {candidate.content}")
            
            # 방법 3: candidate 자체에서 직접 추출
            if not text:
                try:
                    if hasattr(candidate, 'text'):
                        text = candidate.text
                        logger.debug("Text extracted from candidate.text")
                    elif hasattr(candidate, '__dict__'):
                        # candidate의 모든 속성 확인
                        for attr_name in ['text', 'content', 'output']:
                            if hasattr(candidate, attr_name):
                                attr_value = getattr(candidate, attr_name)
                                if isinstance(attr_value, str) and attr_value.strip():
                                    text = attr_value
                                    logger.debug(f"Text extracted from candidate.{attr_name}")
                                    break
                except Exception as e:
                    logger.debug(f"Failed to extract text from candidate: {e}")
            
            if text and text.strip():
                return text.strip()
            
            # 모든 방법 실패
            # MAX_TOKENS인 경우 특별 처리
            if finish_reason_value == 2:
                logger.warning(f"MAX_TOKENS reached but could not extract text. This may indicate the response was truncated before any content was produced.")
                # 빈 문자열 반환 (에러가 아닌 정상적인 상황일 수 있음)
                return ""
            
            logger.error(f"Failed to extract text from response. Candidate: {candidate}")
            logger.error(f"Response type: {type(response)}")
            logger.error(f"Response attributes: {dir(response)}")
            return None
            
        except Exception as e:
            logger.error(f"Failed to generate LLM response: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return None
    
    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 4096,
        temperature: float = 0.3
    ) -> Optional[Dict[str, Any]]:
        """JSON 형식으로 응답 생성
        
        Args:
            system_prompt: 시스템 프롬프트
            user_prompt: 사용자 프롬프트
            max_tokens: 최대 토큰 수
            temperature: 온도 (JSON 생성은 낮은 온도 권장)
        
        Returns:
            파싱된 JSON 딕셔너리 또는 None
        """
        response = self.generate(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=max_tokens,
            temperature=temperature
        )
        
        if not response or not response.strip():
            logger.warning("LLM generated empty or no text. Cannot parse JSON.")
            return None
        
        # JSON 파싱 시도
        try:
            # 응답에서 JSON 부분만 추출 (마크다운 코드 블록 제거)
            response_text = response.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]  # ```json 제거
            if response_text.startswith("```"):
                response_text = response_text[3:]  # ``` 제거
            if response_text.endswith("```"):
                response_text = response_text[:-3]  # ``` 제거
            response_text = response_text.strip()
            
            return json.loads(response_text)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.debug(f"Response text: {response[:500]}")  # 처음 500자만 로그
            return None
