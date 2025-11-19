/**
 * 에러 처리 유틸리티
 * API 에러를 사용자 친화적 메시지로 변환하고 로깅합니다.
 */

/**
 * API 에러를 사용자 친화적 메시지로 변환
 * @param {Error} error - Axios 에러 객체
 * @returns {string} 사용자 친화적 에러 메시지
 */
export const handleApiError = (error) => {
  if (error.response) {
    // 서버 응답 에러 (4xx, 5xx)
    const status = error.response.status;
    const message = error.response.data?.detail || error.response.data?.message;
    
    if (status === 401) {
      // 인증 에러는 별도 처리
      window.dispatchEvent(new CustomEvent('auth:logout'));
      return '인증이 만료되었습니다. 다시 로그인해주세요.';
    }
    
    if (status === 403) {
      return '접근 권한이 없습니다.';
    }
    
    if (status === 404) {
      return '요청한 리소스를 찾을 수 없습니다.';
    }
    
    if (status >= 500) {
      return '서버 오류가 발생했습니다. 잠시 후 다시 시도해주세요.';
    }
    
    return message || `서버 오류가 발생했습니다. (${status})`;
  } else if (error.request) {
    // 요청 전송 실패 (네트워크 에러)
    return '네트워크 연결을 확인해주세요.';
  } else {
    // 기타 에러
    return error.message || '알 수 없는 오류가 발생했습니다.';
  }
};

/**
 * 에러 로깅
 * @param {Error} error - 에러 객체
 * @param {string} context - 에러 발생 컨텍스트 (파일명, 함수명 등)
 */
export const logError = (error, context) => {
  const isDevelopment = import.meta.env.DEV;
  if (isDevelopment) {
    console.error(`[${context}]`, error);
    if (error.response) {
      console.error('Response data:', error.response.data);
      console.error('Response status:', error.response.status);
    }
  }
  // 프로덕션에서는 Sentry 등으로 전송 가능
  // if (!isDevelopment) {
  //   Sentry.captureException(error, { tags: { context } });
  // }
};

