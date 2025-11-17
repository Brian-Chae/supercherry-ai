import api from "./api";

export const marketService = {
  getCurrentPrice: async (symbol, marketCode = "J") => {
    const response = await api.get(`/api/market/current-price/${symbol}`, {
      params: { market_code: marketCode },
    });
    return response.data;
  },

  /**
   * 캔들 데이터 조회
   * @param {string} symbol - 종목 코드
   * @param {string} timeframe - 타임프레임 (1m, 5m, 15m, 1h, 4h, 1d, 1w)
   * @param {object} options - 조회 옵션
   * @param {number} options.limit - 최신 N개 조회
   * @param {string} options.base_date - 특정일 기준 (ISO 8601)
   * @param {number} options.tick_count - Tick 수
   * @param {string} options.start_date - 시작일 (ISO 8601)
   * @param {string} options.end_date - 종료일 (ISO 8601)
   * @param {string} options.order - 정렬 순서 (asc, desc)
   * @param {number} options.offset - 오프셋 (페이징)
   */
  getCandles: async (symbol, timeframe, options = {}) => {
    const params = {
      timeframe,
      ...options,
    };
    const response = await api.get(`/api/market/candles/${symbol}`, { params });
    return response.data;
  },

  /**
   * Market Snapshot 조회
   * @param {string} symbol - 종목 코드
   * @param {string} timeframe - 타임프레임
   * @param {number} limit - 분석에 사용할 캔들 개수 (기본값: 200)
   */
  getSnapshot: async (symbol, timeframe, limit = 200) => {
    const response = await api.get(`/api/market/snapshot/${symbol}`, {
      params: { timeframe, limit },
    });
    return response.data;
  },
};
