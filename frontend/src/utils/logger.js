/**
 * 로깅 유틸리티
 * 개발/프로덕션 환경을 구분하여 로깅합니다.
 */
const isDevelopment = import.meta.env.DEV;

export const logger = {
  /**
   * 일반 로그 (개발 환경에서만)
   * @param {...any} args - 로그할 인자들
   */
  log: (...args) => {
    if (isDevelopment) {
      console.log(...args);
    }
  },
  
  /**
   * 경고 로그 (개발 환경에서만)
   * @param {...any} args - 로그할 인자들
   */
  warn: (...args) => {
    if (isDevelopment) {
      console.warn(...args);
    }
  },
  
  /**
   * 에러 로그 (프로덕션에서도 로깅)
   * @param {...any} args - 로그할 인자들
   */
  error: (...args) => {
    // 에러는 프로덕션에서도 로깅
    console.error(...args);
  },
  
  /**
   * 디버그 로그 (개발 환경에서만)
   * @param {...any} args - 로그할 인자들
   */
  debug: (...args) => {
    if (isDevelopment) {
      console.debug(...args);
    }
  },
};

