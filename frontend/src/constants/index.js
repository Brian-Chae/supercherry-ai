/**
 * 애플리케이션 전역 상수
 */

/**
 * ETF 심볼 코드
 */
export const ETFSymbols = {
  KODEX_200: '069500',
  KODEX_INVERSE: '114800',
};

/**
 * 타임프레임
 */
export const Timeframes = {
  ONE_MIN: '1m',
  FIVE_MIN: '5m',
  FIFTEEN_MIN: '15m',
  ONE_HOUR: '1h',
  FOUR_HOUR: '4h',
  ONE_DAY: '1d',
  ONE_WEEK: '1w',
};

/**
 * 기본값
 */
export const DEFAULT_SYMBOL = ETFSymbols.KODEX_200;
export const DEFAULT_TIMEFRAME = Timeframes.ONE_DAY;
export const DEFAULT_LIMIT = 60;
export const DEBOUNCE_DELAY = 500; // ms

/**
 * 탭 타입
 */
export const TabTypes = {
  COMPREHENSIVE: 'comprehensive',
  KODEX_200: 'kodex200',
  INVERSE: 'inverse',
};

/**
 * 쿼리 모드
 */
export const QueryModes = {
  LIMIT: 'limit',
  DATE_RANGE: 'dateRange',
};

