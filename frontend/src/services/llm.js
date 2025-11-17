import api from './api';

export const llmService = {
  /**
   * LLM 기반 거래 결정 생성
   * @param {object} request - 요청 데이터
   * @param {string} request.symbol - 종목 코드
   * @param {string} request.timeframe - 타임프레임 (1m, 5m, 15m, 1h, 4h, 1d, 1w)
   * @param {number} request.limit - 분석에 사용할 캔들 개수 (기본값: 200)
   */
  makeDecision: async (request) => {
    const response = await api.post('/api/llm/decision', request);
    return response.data;
  },

  /**
   * 시장 분석 (의사결정 없이)
   * @param {object} request - 요청 데이터
   * @param {string} request.symbol - 종목 코드
   * @param {string} request.timeframe - 타임프레임
   * @param {number} request.limit - 분석에 사용할 캔들 개수 (기본값: 200)
   */
  analyzeMarket: async (request) => {
    const response = await api.post('/api/llm/analysis', request);
    return response.data;
  },

  /**
   * LLM 판단 히스토리 조회
   * @param {object} options - 조회 옵션
   * @param {string} options.symbol - 종목 코드 필터 (선택)
   * @param {string} options.timeframe - 타임프레임 필터 (선택)
   * @param {number} options.limit - 조회 개수 (기본값: 50)
   */
  getDecisionHistory: async (options = {}) => {
    const params = {
      limit: options.limit || 50,
      ...(options.symbol && { symbol: options.symbol }),
      ...(options.timeframe && { timeframe: options.timeframe }),
    };
    const response = await api.get('/api/llm/decisions', { params });
    return response.data;
  },

  /**
   * 특정 LLM 판단 상세 조회
   * @param {number} decisionId - 판단 ID
   */
  getDecisionDetail: async (decisionId) => {
    const response = await api.get(`/api/llm/decisions/${decisionId}`);
    return response.data;
  },
};

