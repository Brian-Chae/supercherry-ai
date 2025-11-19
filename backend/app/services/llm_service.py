"""LLM 클라이언트 서비스 (Google Gemini)

Gemini API를 사용하여 LLM 호출을 처리합니다.
"""
import logging
import json
import re
from typing import Dict, Any, Optional, List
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
    
    def _create_safety_settings(self) -> List[Dict[str, Any]]:
        """Safety settings 생성 (금융 분석을 위한)
        
        모든 카테고리를 BLOCK_NONE으로 설정하여 금융 분석이 차단되지 않도록 함.
        
        Returns:
            Safety settings 리스트
        """
        return [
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
    
    def _handle_api_error(self, error: Exception) -> None:
        """API 에러 처리 및 적절한 예외 발생
        
        Args:
            error: 발생한 예외
            
        Raises:
            ValueError: 모델을 찾을 수 없거나 인증 실패, 또는 rate limit 초과 시
        """
        error_str = str(error)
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
            logger.error(f"Gemini API error: {error}")
            raise
    
    def _parse_finish_reason(self, finish_reason: Any) -> tuple[int, str]:
        """finish_reason 파싱
        
        Args:
            finish_reason: Gemini API의 finish_reason 값
            
        Returns:
            (finish_reason_value, finish_reason_name) 튜플
        """
        try:
            if finish_reason is None:
                return (1, "STOP")  # STOP으로 가정
            elif isinstance(finish_reason, int):
                return (finish_reason, f"UNKNOWN_{finish_reason}")
            elif hasattr(finish_reason, 'value'):
                value = finish_reason.value
                name = finish_reason.name if hasattr(finish_reason, 'name') else str(finish_reason)
                return (value, name)
            else:
                return (int(finish_reason), str(finish_reason))
        except (ValueError, TypeError, AttributeError) as e:
            logger.debug(f"finish_reason 파싱 실패: {e}, finish_reason={finish_reason}")
            return (1, str(finish_reason) if finish_reason else "STOP")
    
    def _handle_finish_reason(self, finish_reason_value: int, finish_reason_name: str, candidate: Any) -> Optional[str]:
        """finish_reason 처리 및 검증
        
        Args:
            finish_reason_value: finish_reason의 정수 값
            finish_reason_name: finish_reason의 이름
            candidate: Gemini API 응답의 candidate 객체
            
        Returns:
            None: 응답이 차단되었거나 문제가 있는 경우
            "continue": 정상적으로 계속 진행 가능한 경우
        """
        if finish_reason_value == 3:  # SAFETY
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
            if not candidate.content or not hasattr(candidate.content, 'parts') or not candidate.content.parts:
                logger.warning("MAX_TOKENS reached but no content was generated. This may indicate the response was truncated before any content was produced.")
            return "continue"
        elif finish_reason_value != 1:  # STOP (1)이 정상
            logger.warning(f"Unexpected finish_reason: {finish_reason_name} ({finish_reason_value})")
        
        return "continue"
    
    def _extract_text_from_response(self, response: Any, candidate: Any) -> Optional[str]:
        """응답에서 텍스트 추출 (여러 방법 시도)
        
        Args:
            response: Gemini API 응답 객체
            candidate: 응답의 candidate 객체
            
        Returns:
            추출된 텍스트 또는 None
        """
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
        
        # 방법 3: candidate.content.parts 사용
        if not text and candidate.content:
            text = self._extract_text_from_candidate_content(candidate.content)
            if text:
                return text
        
        # 방법 4: candidate 자체에서 직접 추출
        if not text:
            text = self._extract_text_from_candidate(candidate)
            if text:
                return text
        
        return text.strip() if text and text.strip() else None
    
    def _extract_text_from_candidate_content(self, content: Any) -> Optional[str]:
        """candidate.content에서 텍스트 추출
        
        Args:
            content: candidate.content 객체
            
        Returns:
            추출된 텍스트 또는 None
        """
        try:
            # parts 속성이 있는 경우
            if hasattr(content, 'parts') and content.parts:
                text_parts = []
                for part in content.parts:
                    if hasattr(part, 'text') and part.text:
                        text_parts.append(part.text)
                
                if text_parts:
                    text = "\n".join(text_parts)
                    logger.debug("Text extracted from candidate.content.parts")
                    return text
                else:
                    logger.warning(f"No text found in content parts. Parts count: {len(content.parts)}")
            # parts가 없지만 content 자체가 문자열인 경우
            elif isinstance(content, str):
                logger.debug("Text extracted from candidate.content (string)")
                return content
            # content가 dict 형태인 경우
            elif isinstance(content, dict):
                # 다양한 키 시도
                for key in ['text', 'content', 'parts']:
                    if key in content:
                        if isinstance(content[key], str):
                            logger.debug(f"Text extracted from candidate.content['{key}']")
                            return content[key]
                        elif isinstance(content[key], list):
                            # 리스트인 경우 첫 번째 요소에서 텍스트 추출
                            for item in content[key]:
                                if isinstance(item, dict) and 'text' in item:
                                    logger.debug(f"Text extracted from candidate.content['{key}'][0]['text']")
                                    return item['text']
                                elif isinstance(item, str):
                                    logger.debug(f"Text extracted from candidate.content['{key}'][0]")
                                    return item
            else:
                # content 객체의 속성 확인
                if hasattr(content, 'text'):
                    logger.debug("Text extracted from candidate.content.text")
                    return content.text
                elif hasattr(content, '__dict__'):
                    # 객체의 모든 속성 확인
                    for attr_name in ['text', 'content', 'parts']:
                        if hasattr(content, attr_name):
                            attr_value = getattr(content, attr_name)
                            if isinstance(attr_value, str) and attr_value.strip():
                                logger.debug(f"Text extracted from candidate.content.{attr_name}")
                                return attr_value
                            elif isinstance(attr_value, list) and attr_value:
                                # 리스트의 첫 번째 요소 확인
                                first_item = attr_value[0]
                                if isinstance(first_item, str):
                                    logger.debug(f"Text extracted from candidate.content.{attr_name}[0]")
                                    return first_item
                                elif hasattr(first_item, 'text'):
                                    logger.debug(f"Text extracted from candidate.content.{attr_name}[0].text")
                                    return first_item.text
        except Exception as e:
            logger.warning(f"Failed to extract text from candidate.content: {e}")
            logger.debug(f"candidate.content type: {type(content)}")
            logger.debug(f"candidate.content: {content}")
        
        return None
    
    def _extract_text_from_candidate(self, candidate: Any) -> Optional[str]:
        """candidate 자체에서 텍스트 추출
        
        Args:
            candidate: Gemini API 응답의 candidate 객체
            
        Returns:
            추출된 텍스트 또는 None
        """
        try:
            if hasattr(candidate, 'text'):
                logger.debug("Text extracted from candidate.text")
                return candidate.text
            elif hasattr(candidate, '__dict__'):
                # candidate의 모든 속성 확인
                for attr_name in ['text', 'content', 'output']:
                    if hasattr(candidate, attr_name):
                        attr_value = getattr(candidate, attr_name)
                        if isinstance(attr_value, str) and attr_value.strip():
                            logger.debug(f"Text extracted from candidate.{attr_name}")
                            return attr_value
        except Exception as e:
            logger.debug(f"Failed to extract text from candidate: {e}")
        
        return None
    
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
            effective_max_tokens = max(max_tokens, 256)
            
            generation_config = genai.types.GenerationConfig(
                max_output_tokens=effective_max_tokens,
                temperature=temperature
            )
            
            # Safety settings 생성
            safety_settings = self._create_safety_settings()
            
            # API 호출
            try:
                response = self.model.generate_content(
                    full_prompt,
                    generation_config=generation_config,
                    safety_settings=safety_settings
                )
            except Exception as api_error:
                self._handle_api_error(api_error)
                return None
            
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
            
            # finish_reason 파싱 및 처리
            finish_reason_value, finish_reason_name = self._parse_finish_reason(candidate.finish_reason)
            should_continue = self._handle_finish_reason(finish_reason_value, finish_reason_name, candidate)
            
            if should_continue is None:
                return None
            
            # 텍스트 추출
            text = self._extract_text_from_response(response, candidate)
            
            if text:
                return text
            
            # MAX_TOKENS인 경우 특별 처리
            if finish_reason_value == 2:
                logger.warning("MAX_TOKENS reached but could not extract text. This may indicate the response was truncated before any content was produced.")
                return ""
            
            # 모든 방법 실패
            logger.error(f"Failed to extract text from response. Candidate: {candidate}")
            logger.error(f"Response type: {type(response)}")
            logger.error(f"Response attributes: {dir(response)}")
            return None
            
        except ValueError:
            # _handle_api_error에서 발생한 ValueError는 그대로 전파
            raise
        except Exception as e:
            logger.error(f"Failed to generate LLM response: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return None
    
    def _extract_json_from_markdown(self, text: str) -> str:
        """마크다운 코드 블록에서 JSON 추출
        
        Args:
            text: 마크다운 코드 블록이 포함된 텍스트
            
        Returns:
            추출된 JSON 텍스트
        """
        response_text = text.strip()
        
        # 마크다운 코드 블록 제거 (여러 패턴 시도)
        if "```json" in response_text:
            # ```json ... ``` 패턴 추출
            json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(1).strip()
            else:
                # ```json으로 시작하는 경우
                response_text = re.sub(r'^```json\s*', '', response_text, flags=re.MULTILINE)
                response_text = re.sub(r'\s*```\s*$', '', response_text, flags=re.MULTILINE)
        elif "```" in response_text:
            # 일반 ``` ... ``` 패턴 추출
            json_match = re.search(r'```\s*(.*?)\s*```', response_text, re.DOTALL)
            if json_match:
                response_text = json_match.group(1).strip()
            else:
                # ```로 시작/끝나는 경우
                response_text = re.sub(r'^```\s*', '', response_text, flags=re.MULTILINE)
                response_text = re.sub(r'\s*```\s*$', '', response_text, flags=re.MULTILINE)
        
        return response_text.strip()
    
    def _extract_balanced_json_object(self, text: str) -> str:
        """중괄호 균형을 맞춰서 JSON 객체 추출
        
        Args:
            text: JSON이 포함된 텍스트
            
        Returns:
            균형잡힌 JSON 객체 문자열
        """
        # JSON 객체 시작/끝 찾기 (중괄호로 감싸진 부분만 추출)
        first_brace = text.find('{')
        if first_brace == -1:
            return text
        
        # 첫 번째 { 부터 시작하여 균형잡힌 중괄호 찾기
        brace_count = 0
        last_brace = -1
        for i in range(first_brace, len(text)):
            if text[i] == '{':
                brace_count += 1
            elif text[i] == '}':
                brace_count -= 1
                if brace_count == 0:
                    last_brace = i
                    break
        
        if last_brace != -1:
            return text[first_brace:last_brace + 1]
        else:
            # 중괄호가 닫히지 않은 경우, 마지막 } 찾기
            last_brace = text.rfind('}')
            if last_brace != -1:
                return text[first_brace:last_brace + 1]
        
        return text
    
    def _extract_json_objects_by_balance(self, text: str) -> List[str]:
        """중괄호 균형을 맞춰서 여러 JSON 객체 추출
        
        Args:
            text: JSON이 포함된 텍스트
            
        Returns:
            추출된 JSON 객체 문자열 리스트
        """
        objects = []
        i = 0
        while i < len(text):
            if text[i] == '{':
                start = i
                brace_count = 0
                in_string = False
                escape_next = False
                
                for j in range(i, len(text)):
                    if escape_next:
                        escape_next = False
                        continue
                    
                    if text[j] == '\\':
                        escape_next = True
                        continue
                    
                    if text[j] == '"' and not escape_next:
                        in_string = not in_string
                        continue
                    
                    if not in_string:
                        if text[j] == '{':
                            brace_count += 1
                        elif text[j] == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                objects.append(text[start:j+1])
                                i = j + 1
                                break
                else:
                    # 루프가 break 없이 끝난 경우 (중괄호가 닫히지 않음)
                    i += 1
            else:
                i += 1
        return objects
    
    def _recover_json(self, response_text: str, error: json.JSONDecodeError) -> Optional[Dict[str, Any]]:
        """JSON 파싱 실패 시 복구 시도
        
        Args:
            response_text: 파싱하려는 텍스트
            error: 발생한 JSONDecodeError
            
        Returns:
            복구된 JSON 딕셔너리 또는 None
        """
        # 에러 위치 주변 텍스트 확인
        error_pos = getattr(error, 'pos', None)
        if error_pos:
            start = max(0, error_pos - 100)
            end = min(len(response_text), error_pos + 100)
            logger.debug(f"Error context: ...{response_text[start:end]}...")
        
        # 중괄호 균형을 맞춰서 JSON 객체 추출
        json_candidates = self._extract_json_objects_by_balance(response_text)
        if json_candidates:
            # 가장 긴 JSON 객체 시도
            for json_candidate in sorted(json_candidates, key=len, reverse=True):
                try:
                    parsed = json.loads(json_candidate)
                    logger.info(f"JSON 복구 성공: 중괄호 균형 방식 사용 (원본 길이: {len(response_text)}, 복구된 길이: {len(json_candidate)})")
                    return parsed
                except json.JSONDecodeError:
                    continue
        
        # 에러 위치 이전까지만 파싱 시도 (부분 JSON)
        if error_pos and error_pos > 0:
            try:
                partial_text = response_text[:error_pos]
                last_brace = partial_text.rfind('}')
                if last_brace > 0:
                    first_brace = partial_text.rfind('{', 0, last_brace)
                    if first_brace >= 0:
                        partial_json = partial_text[first_brace:last_brace+1]
                        parsed = json.loads(partial_json)
                        logger.warning(f"부분 JSON 복구 성공: 에러 위치 이전까지 파싱 (길이: {len(partial_json)})")
                        return parsed
            except Exception:
                pass
        
        return None
    
    def _parse_json_response(self, response_text: str) -> Optional[Dict[str, Any]]:
        """JSON 응답 파싱
        
        Args:
            response_text: 파싱할 텍스트
            
        Returns:
            파싱된 JSON 딕셔너리 또는 None
        """
        # 마크다운 코드 블록 제거
        cleaned_text = self._extract_json_from_markdown(response_text)
        
        # 중괄호 균형을 맞춰서 JSON 객체 추출
        json_text = self._extract_balanced_json_object(cleaned_text)
        
        # JSON 파싱 시도
        try:
            parsed_json = json.loads(json_text)
            logger.debug(f"JSON 파싱 성공: {len(json_text)} 문자")
            return parsed_json
        except json.JSONDecodeError as e:
            logger.warning(f"JSON 파싱 실패 (복구 시도 중): {e}")
            logger.debug(f"Error position: line {e.lineno if hasattr(e, 'lineno') else 'N/A'}, column {e.colno if hasattr(e, 'colno') else 'N/A'}")
            
            # 복구 시도
            recovered = self._recover_json(response_text, e)
            if recovered:
                return recovered
            
            logger.error("JSON 파싱 완전 실패: 복구 불가능")
            logger.debug(f"Response text (first 2000 chars): {response_text[:2000]}")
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
        
        return self._parse_json_response(response)
