import api from './api';
import { ETFSymbols, Timeframes } from '../constants';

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

  /**
   * 일봉 기준 분석 생성 (수동)
   * @param {object} request - 요청 데이터
   * @param {string} request.symbol - 종목 코드
   * @param {number} request.limit - 분석에 사용할 캔들 개수 (기본값: 240)
   */
  generateDailyAnalysis: async (request) => {
    const response = await api.post('/api/llm/daily-analysis', request);
    return response.data;
  },

  /**
   * 종합 분석 생성 (두 ETF 비교)
   * @param {object} request - 요청 데이터
   * @param {string} request.symbol1 - 첫 번째 종목 코드 (기본값: ETFSymbols.KODEX_200)
   * @param {string} request.symbol2 - 두 번째 종목 코드 (기본값: ETFSymbols.KODEX_INVERSE)
   * @param {number} request.limit - 분석에 사용할 캔들 개수 (기본값: 240)
   */
  generateComprehensiveAnalysis: async (request) => {
    const response = await api.post('/api/llm/comprehensive-analysis', {
      symbol1: request.symbol1 || ETFSymbols.KODEX_200,
      symbol2: request.symbol2 || ETFSymbols.KODEX_INVERSE,
      limit: request.limit || 240,
    });
    return response.data;
  },

  /**
   * 일일 분석 히스토리 조회
   * @param {object} options - 조회 옵션
   * @param {string} options.symbol - 종목 코드 필터 (선택)
   * @param {string} options.analysis_type - 분석 타입 필터 (DAILY_AUTO, MANUAL, COMPREHENSIVE)
   * @param {number} options.limit - 조회 개수 (기본값: 50)
   */
  getDailyAnalysisHistory: async (options = {}) => {
    const params = {
      limit: options.limit || 50,
      timeframe: Timeframes.ONE_DAY,  // 일봉 고정
      ...(options.symbol && { symbol: options.symbol }),
    };
    const response = await api.get('/api/llm/decisions', { params });
    // analysis_type 필터링은 클라이언트 측에서 수행
    let data = response.data;
    
    // action이 "ANALYSIS"인 것만 필터링 (일일 분석 리포트만)
    data = data.filter(d => d.action === 'ANALYSIS');
    
    if (options.analysis_type) {
      data = data.filter(d => d.analysis_type === options.analysis_type);
    }
    
    // created_at 기준으로 정렬 (최신순)
    data.sort((a, b) => {
      return new Date(b.created_at) - new Date(a.created_at);
    });
    
    return data;
  },
};

