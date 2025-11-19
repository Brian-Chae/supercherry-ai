import { useState, useEffect, useRef } from 'react';
import { marketService } from '../services/market';
import { realtimeService } from '../services/realtime';
import { llmService } from '../services/llm';
import MarketSnapshot from '../components/MarketSnapshot';
import CandleChart from '../components/CandleChart';
import DailyAnalysisReport from '../components/DailyAnalysisReport';
import ComprehensiveAnalysis from '../components/ComprehensiveAnalysis';
import { ETFSymbols, Timeframes, DEFAULT_SYMBOL, DEFAULT_TIMEFRAME, DEFAULT_LIMIT, TabTypes, QueryModes } from '../constants';
import { handleApiError, logError } from '../utils/errorHandler';
import { logger } from '../utils/logger';

const Market = () => {
  // 탭 상태
  const [activeTab, setActiveTab] = useState(TabTypes.COMPREHENSIVE);
  
  // 각 탭별 데이터
  const [symbol, setSymbol] = useState(DEFAULT_SYMBOL);
  const [timeframe, setTimeframe] = useState(DEFAULT_TIMEFRAME);
  const [price, setPrice] = useState(null);
  const [snapshot, setSnapshot] = useState(null);
  const [candles, setCandles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [isRealtime, setIsRealtime] = useState(false);
  const [error, setError] = useState(null);
  const priceUpdateRef = useRef(null);
  const candlesRef = useRef([]);
  const isRealtimeRef = useRef(false);

  // 종합 분석 데이터
  const [comprehensiveData, setComprehensiveData] = useState(null);
  const [comprehensiveLoading, setComprehensiveLoading] = useState(false);
  
  // 일일 분석 리포트
  const [dailyAnalysis, setDailyAnalysis] = useState(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);

  // 캔들 조회 옵션
  const [queryMode, setQueryMode] = useState(QueryModes.LIMIT);
  const [limit, setLimit] = useState(DEFAULT_LIMIT);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  
  // 차트 표시 옵션
  const [showOrderBlocks, setShowOrderBlocks] = useState(true);
  const [showFVG, setShowFVG] = useState(true);
  const [showSupport, setShowSupport] = useState(true);
  const [showResistance, setShowResistance] = useState(true);

  const timeframes = [
    { value: Timeframes.ONE_MIN, label: '1분' },
    { value: Timeframes.FIVE_MIN, label: '5분' },
    { value: Timeframes.FIFTEEN_MIN, label: '15분' },
    { value: Timeframes.ONE_HOUR, label: '1시간' },
    { value: Timeframes.FOUR_HOUR, label: '4시간' },
    { value: Timeframes.ONE_DAY, label: '일봉' },
    { value: Timeframes.ONE_WEEK, label: '주봉' },
  ];

  // 오늘 날짜를 기본 종료일로 설정
  useEffect(() => {
    const today = new Date();
    const todayStr = today.toISOString().split('T')[0];
    setEndDate(todayStr);
    
    // 시작일은 30일 전으로 설정
    const thirtyDaysAgo = new Date(today);
    thirtyDaysAgo.setDate(today.getDate() - 30);
    const startStr = thirtyDaysAgo.toISOString().split('T')[0];
    setStartDate(startStr);
  }, []);

  useEffect(() => {
    // 컴포넌트 마운트 시 WebSocket 연결
    realtimeService.connect();
    
    // 가격 업데이트 리스너
    priceUpdateRef.current = (priceData) => {
      if (priceData.symbol === symbol) {
        // KIS API 응답 형식으로 변환
        setPrice({
          output: {
            stck_prpr: priceData.current_price?.toString(),
            prdy_vrss: priceData.change?.toString(),
            prdy_ctrt: priceData.change_rate?.toString(),
            acml_vol: priceData.volume?.toString(),
            stck_hgpr: priceData.high?.toString(),
            stck_lwpr: priceData.low?.toString(),
            stck_oprc: priceData.open?.toString(),
          }
        });
        
        // 차트의 마지막 캔들(오늘 날짜/시간) 업데이트
        const currentCandles = candlesRef.current;
        const currentIsRealtime = isRealtimeRef.current;
        const currentTimeframe = timeframe; // 타임프레임 참조
        
        if (currentCandles.length > 0 && currentIsRealtime) {
          const now = new Date();
          const todayStr = now.toISOString().split('T')[0]; // YYYY-MM-DD 형식
          
          // 오늘 날짜/시간의 캔들 찾기 (마지막 캔들이 오늘인지 확인)
          setCandles(prevCandles => {
            const updatedCandles = [...prevCandles];
            const lastCandle = updatedCandles[updatedCandles.length - 1];
            
            if (lastCandle) {
              const candleDate = new Date(lastCandle.timestamp);
              const candleDateStr = candleDate.toISOString().split('T')[0];
              
              // 타임프레임에 따라 오늘 데이터인지 확인
              let isTodayCandle = false;
              if (currentTimeframe === '1d') {
                // 일봉: 날짜만 비교
                isTodayCandle = candleDateStr === todayStr;
              } else {
                // 분봉/시간봉: 날짜와 시간 비교 (같은 날이면 업데이트)
                isTodayCandle = candleDateStr === todayStr;
              }
              
              // 마지막 캔들이 오늘 날짜/시간이면 업데이트
              if (isTodayCandle) {
                const currentPrice = parseFloat(priceData.current_price) || parseFloat(lastCandle.close);
                const volume = parseFloat(priceData.volume) || parseFloat(lastCandle.volume);
                const high = parseFloat(priceData.high) || parseFloat(lastCandle.high);
                const low = parseFloat(priceData.low) || parseFloat(lastCandle.low);
                const open = parseFloat(priceData.open) || parseFloat(lastCandle.open);
                
                // 고가/저가 업데이트 (현재가가 더 높거나 낮으면)
                const updatedHigh = Math.max(parseFloat(lastCandle.high), currentPrice, high);
                const updatedLow = Math.min(parseFloat(lastCandle.low), currentPrice, low);
                
                updatedCandles[updatedCandles.length - 1] = {
                  ...lastCandle,
                  close: currentPrice,
                  high: updatedHigh,
                  low: updatedLow,
                  open: open || lastCandle.open, // 시가는 변경되지 않으면 유지
                  volume: volume,
                };
                
                logger.log('[Market] 실시간 캔들 업데이트:', {
                  timeframe: currentTimeframe,
                  timestamp: lastCandle.timestamp,
                  close: currentPrice,
                  volume: volume,
                  high: updatedHigh,
                  low: updatedLow,
                });
                
                // ref도 업데이트
                candlesRef.current = updatedCandles;
              }
            }
            
            return updatedCandles;
          });
        }
      }
    };
    
    realtimeService.on('price_update', priceUpdateRef.current);
    
    // 초기 데이터 리스너
    const handleInitialData = (data) => {
      if (symbol && data[symbol]) {
        const priceData = data[symbol];
        setPrice({
          output: {
            stck_prpr: priceData.current_price?.toString(),
            prdy_vrss: priceData.change?.toString(),
            prdy_ctrt: priceData.change_rate?.toString(),
            acml_vol: priceData.volume?.toString(),
            stck_hgpr: priceData.high?.toString(),
            stck_lwpr: priceData.low?.toString(),
            stck_oprc: priceData.open?.toString(),
          }
        });
      }
    };
    
    realtimeService.on('initial_data', handleInitialData);
    
    return () => {
      // 컴포넌트 언마운트 시 정리
      if (priceUpdateRef.current) {
        realtimeService.off('price_update', priceUpdateRef.current);
      }
      realtimeService.off('initial_data', handleInitialData);
      if (symbol) {
        realtimeService.unsubscribe(symbol);
      }
    };
  }, [symbol]);
  
  // candles와 isRealtime ref 업데이트
  useEffect(() => {
    candlesRef.current = candles;
  }, [candles]);
  
  useEffect(() => {
    isRealtimeRef.current = isRealtime;
  }, [isRealtime]);

  const handleSearch = async () => {
    if (!symbol.trim()) {
      setError('종목 코드를 입력해주세요.');
      return;
    }
    
    // 날짜 범위 모드일 때 검증
    if (queryMode === QueryModes.DATE_RANGE) {
      if (!startDate || !endDate) {
        setError('시작일과 종료일을 모두 입력해주세요.');
        return;
      }
      if (new Date(startDate) > new Date(endDate)) {
        setError('시작일은 종료일보다 이전이어야 합니다.');
        return;
      }
    }
    
    setLoading(true);
    setError(null);
    
    try {
      // 캔들 조회 옵션 구성
      let candleOptions = {};
      
      if (queryMode === QueryModes.LIMIT) {
        // limit 모드: 최신 N개를 가져온 후 시간순으로 정렬
        candleOptions.limit = limit;
        candleOptions.order = 'desc'; // 최신순으로 가져오기
      } else if (queryMode === QueryModes.DATE_RANGE) {
        // 날짜 범위 모드: 시간순으로 정렬
        candleOptions.start_date = `${startDate}T00:00:00`;
        candleOptions.end_date = `${endDate}T23:59:59`;
        candleOptions.order = 'asc'; // 시간순 정렬
      }
      
      // 병렬로 현재가, 스냅샷, 캔들 데이터 조회
      const [priceData, snapshotData, candlesData] = await Promise.all([
        marketService.getCurrentPrice(symbol),
        marketService.getSnapshot(symbol, timeframe, 200),
        marketService.getCandles(symbol, timeframe, candleOptions),
      ]);
      
      setPrice(priceData);
      setSnapshot(snapshotData);
      // 캔들 데이터를 시간순으로 정렬 (항상 오름차순)
      const sortedCandles = (candlesData.candles || []).sort((a, b) => {
        return new Date(a.timestamp) - new Date(b.timestamp);
      });
      
      // 디버깅: 첫 번째와 마지막 캔들 정보 출력
      if (sortedCandles.length > 0) {
        const first = sortedCandles[0];
        const last = sortedCandles[sortedCandles.length - 1];
        logger.log(`[Market] 조회된 캔들 개수: ${sortedCandles.length}`);
        logger.log(`[Market] 첫 번째 캔들: ${new Date(first.timestamp).toLocaleString('ko-KR')} - 종가: ${first.close}`);
        logger.log(`[Market] 마지막 캔들: ${new Date(last.timestamp).toLocaleString('ko-KR')} - 종가: ${last.close}`);
        logger.log(`[Market] 조회 옵션:`, candleOptions);
      }
      
      setCandles(sortedCandles);
      candlesRef.current = sortedCandles; // ref도 업데이트
    } catch (err) {
      logError(err, 'Market.handleSearch');
      setError(handleApiError(err));
      setPrice(null);
      setSnapshot(null);
      setCandles([]);
    } finally {
      setLoading(false);
    }
  };

  // 타임프레임 변경 시 자동 조회 (이미 데이터가 있을 때만)
  useEffect(() => {
    if (symbol && snapshot && !loading) {
      handleSearch();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [timeframe]);

  // limit, startDate, endDate 변경 시 자동 조회 (이미 데이터가 있을 때만)
  useEffect(() => {
    if (symbol && snapshot && !loading && candles.length > 0) {
      // debounce를 위해 짧은 지연 후 조회
      const timer = setTimeout(() => {
        handleSearch();
      }, 500); // 500ms 지연
      
      return () => clearTimeout(timer);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limit, startDate, endDate, queryMode]);

  const handleRealtimeToggle = () => {
    if (!symbol) {
      alert('종목 코드를 먼저 입력해주세요.');
      return;
    }
    
    if (isRealtime) {
      // 실시간 업데이트 중지
      realtimeService.unsubscribe(symbol);
      setIsRealtime(false);
    } else {
      // 실시간 업데이트 시작
      realtimeService.subscribe(symbol);
      setIsRealtime(true);
    }
  };

  // 컴포넌트 마운트 시 초기 데이터 로드 (종합 탭이 아닐 때만)
  useEffect(() => {
    if (symbol && activeTab !== 'comprehensive') {
      handleSearch();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // 초기 로드만

  // 탭별 심볼 설정
  useEffect(() => {
    if (activeTab === TabTypes.KODEX_200) {
      setSymbol(ETFSymbols.KODEX_200);
    } else if (activeTab === TabTypes.INVERSE) {
      setSymbol(ETFSymbols.KODEX_INVERSE);
    }
  }, [activeTab]);

  // symbol 변경 시 자동 조회 (종합 탭이 아닐 때만)
  useEffect(() => {
    if (symbol && activeTab !== TabTypes.COMPREHENSIVE && !loading) {
      // 탭 변경으로 인한 symbol 변경인 경우에만 자동 조회
      const isTabChange = activeTab === TabTypes.KODEX_200 && symbol === ETFSymbols.KODEX_200 ||
                         activeTab === TabTypes.INVERSE && symbol === ETFSymbols.KODEX_INVERSE;
      if (isTabChange) {
        handleSearch();
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [symbol, activeTab]);

  // 종합 분석 생성
  const handleGenerateComprehensive = async () => {
    setComprehensiveLoading(true);
    setError(null);
    try {
      const result = await llmService.generateComprehensiveAnalysis({
        symbol1: ETFSymbols.KODEX_200,
        symbol2: ETFSymbols.KODEX_INVERSE,
        limit: 240
      });
      setComprehensiveData(result);
    } catch (err) {
      logError(err, 'Market.handleGenerateComprehensive');
      setError(handleApiError(err));
    } finally {
      setComprehensiveLoading(false);
    }
  };

  // 일일 분석 생성
  const handleGenerateDailyAnalysis = async (targetSymbol) => {
    setAnalysisLoading(true);
    setError(null);
    try {
      const result = await llmService.generateDailyAnalysis({
        symbol: targetSymbol || symbol,
        limit: 240
      });
      logger.log('[Market] 일일 분석 생성 결과:', result);
      
      // result는 { symbol, timeframe, snapshot, playbooks, analysis } 형식
      setDailyAnalysis({
        snapshot: result.snapshot,
        analysis: result.analysis || {}
      });
      // 스냅샷도 업데이트
      if (result.snapshot) {
        setSnapshot(result.snapshot);
      }
    } catch (err) {
      logError(err, 'Market.handleGenerateDailyAnalysis');
      setError(handleApiError(err));
    } finally {
      setAnalysisLoading(false);
    }
  };

  // 최신 분석 리포트 자동 로드
  useEffect(() => {
    const loadLatestAnalysis = async () => {
      try {
        logger.log('[Market] 최신 분석 리포트 로드 시작:', activeTab);
        
        if (activeTab === TabTypes.COMPREHENSIVE) {
          // 종합 분석 조회 (symbol 파라미터 없이 analysis_type만으로 조회)
          const history = await llmService.getDailyAnalysisHistory({
            analysis_type: 'COMPREHENSIVE',
            limit: 10  // 더 많이 가져와서 최신 것 찾기
          });
          
          logger.log('[Market] 종합 분석 조회 결과:', history.length, '개');
          
          if (history.length > 0) {
            // 최신 것 찾기 (created_at 기준)
            const latest = history.sort((a, b) => {
              return new Date(b.created_at) - new Date(a.created_at);
            })[0];
            
            logger.log('[Market] 최신 종합 분석:', latest);
            
            // reasoning에서 종합 분석 데이터 파싱
            if (latest.reasoning) {
              try {
                let analysisData = {};
                
                // reasoning이 문자열인지 객체인지 확인
                if (typeof latest.reasoning === 'string') {
                  if (latest.reasoning.trim().startsWith('{')) {
                    analysisData = JSON.parse(latest.reasoning);
                  } else {
                    logger.warn('[Market] reasoning이 JSON 형식이 아님:', latest.reasoning.substring(0, 100));
                  }
                } else if (typeof latest.reasoning === 'object') {
                  analysisData = latest.reasoning;
                }
                
                logger.log('[Market] 파싱된 종합 분석 데이터:', {
                  reasoningType: typeof latest.reasoning,
                  hasComprehensiveAnalysis: !!analysisData.comprehensive_analysis,
                  hasAnalysis1: !!analysisData.analysis1,
                  hasAnalysis2: !!analysisData.analysis2,
                  analysis1Keys: analysisData.analysis1 ? Object.keys(analysisData.analysis1) : [],
                  analysis2Keys: analysisData.analysis2 ? Object.keys(analysisData.analysis2) : []
                });
                
                // 종합 분석 형식으로 변환
                if (analysisData.comprehensive_analysis) {
                  const comprehensiveDataObj = {
                    comprehensive_analysis: analysisData.comprehensive_analysis,
                    snapshot1: analysisData.snapshot1 || latest.snapshot?.snapshot1 || null,
                    snapshot2: analysisData.snapshot2 || latest.snapshot?.snapshot2 || null,
                    analysis1: analysisData.analysis1 || null,
                    analysis2: analysisData.analysis2 || null
                  };
                  
                  logger.log('[Market] 종합 분석 데이터 설정:', {
                    hasComprehensive: !!comprehensiveDataObj.comprehensive_analysis,
                    hasSnapshot1: !!comprehensiveDataObj.snapshot1,
                    hasSnapshot2: !!comprehensiveDataObj.snapshot2,
                    hasAnalysis1: !!comprehensiveDataObj.analysis1,
                    hasAnalysis2: !!comprehensiveDataObj.analysis2,
                    analysis1Keys: comprehensiveDataObj.analysis1 ? Object.keys(comprehensiveDataObj.analysis1) : [],
                    analysis2Keys: comprehensiveDataObj.analysis2 ? Object.keys(comprehensiveDataObj.analysis2) : [],
                    analysis1Content: comprehensiveDataObj.analysis1,
                    analysis2Content: comprehensiveDataObj.analysis2
                  });
                  
                  // analysis1, analysis2가 없으면 개별 ETF 분석을 별도로 조회
                  if (!comprehensiveDataObj.analysis1 || Object.keys(comprehensiveDataObj.analysis1).length === 0) {
                    logger.warn('[Market] analysis1이 없음, 개별 분석 조회 시도');
                    try {
                      const kodex200History = await llmService.getDailyAnalysisHistory({
                        symbol: ETFSymbols.KODEX_200,
                        limit: 1
                      });
                      const kodex200Latest = kodex200History
                        .filter(d => (d.analysis_type === 'DAILY_AUTO' || d.analysis_type === 'MANUAL'))
                        .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0];
                      
                      if (kodex200Latest && kodex200Latest.reasoning) {
                        try {
                          const parsed = typeof kodex200Latest.reasoning === 'string' 
                            ? JSON.parse(kodex200Latest.reasoning)
                            : kodex200Latest.reasoning;
                          if (parsed && Object.keys(parsed).length > 0) {
                            comprehensiveDataObj.analysis1 = parsed;
                            if (!comprehensiveDataObj.snapshot1 && kodex200Latest.snapshot) {
                              comprehensiveDataObj.snapshot1 = kodex200Latest.snapshot;
                            }
                            logger.log('[Market] analysis1 개별 조회 성공');
                          }
                        } catch (e) {
                          logError(e, 'Market.loadLatestAnalysis.analysis1.parse');
                        }
                      }
                    } catch (e) {
                      logError(e, 'Market.loadLatestAnalysis.analysis1.fetch');
                    }
                    
                    if (!comprehensiveDataObj.analysis1 || Object.keys(comprehensiveDataObj.analysis1).length === 0) {
                      comprehensiveDataObj.analysis1 = {};
                    }
                  }
                  
                  if (!comprehensiveDataObj.analysis2 || Object.keys(comprehensiveDataObj.analysis2).length === 0) {
                    logger.warn('[Market] analysis2가 없음, 개별 분석 조회 시도');
                    try {
                      const inverseHistory = await llmService.getDailyAnalysisHistory({
                        symbol: ETFSymbols.KODEX_INVERSE,
                        limit: 1
                      });
                      const inverseLatest = inverseHistory
                        .filter(d => (d.analysis_type === 'DAILY_AUTO' || d.analysis_type === 'MANUAL'))
                        .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0];
                      
                      if (inverseLatest && inverseLatest.reasoning) {
                        try {
                          const parsed = typeof inverseLatest.reasoning === 'string' 
                            ? JSON.parse(inverseLatest.reasoning)
                            : inverseLatest.reasoning;
                          if (parsed && Object.keys(parsed).length > 0) {
                            comprehensiveDataObj.analysis2 = parsed;
                            if (!comprehensiveDataObj.snapshot2 && inverseLatest.snapshot) {
                              comprehensiveDataObj.snapshot2 = inverseLatest.snapshot;
                            }
                            logger.log('[Market] analysis2 개별 조회 성공');
                          }
                        } catch (e) {
                          logError(e, 'Market.loadLatestAnalysis.analysis2.parse');
                        }
                      }
                    } catch (e) {
                      logError(e, 'Market.loadLatestAnalysis.analysis2.fetch');
                    }
                    
                    if (!comprehensiveDataObj.analysis2 || Object.keys(comprehensiveDataObj.analysis2).length === 0) {
                      comprehensiveDataObj.analysis2 = {};
                    }
                  }
                  
                  setComprehensiveData(comprehensiveDataObj);
                  logger.log('[Market] 종합 분석 데이터 설정 완료:', {
                    hasAnalysis1: !!comprehensiveDataObj.analysis1 && Object.keys(comprehensiveDataObj.analysis1).length > 0,
                    hasAnalysis2: !!comprehensiveDataObj.analysis2 && Object.keys(comprehensiveDataObj.analysis2).length > 0,
                    analysis1Keys: comprehensiveDataObj.analysis1 ? Object.keys(comprehensiveDataObj.analysis1) : [],
                    analysis2Keys: comprehensiveDataObj.analysis2 ? Object.keys(comprehensiveDataObj.analysis2) : []
                  });
                } else {
                  logger.warn('[Market] comprehensive_analysis 필드가 없음:', analysisData);
                  // analysisData 자체가 comprehensive_analysis 형식일 수도 있음
                  if (analysisData.allocation || analysisData.market_condition) {
                    logger.log('[Market] analysisData가 comprehensive_analysis 형식으로 보임, 재구성 시도');
                    setComprehensiveData({
                      comprehensive_analysis: analysisData,
                      snapshot1: latest.snapshot?.snapshot1 || null,
                      snapshot2: latest.snapshot?.snapshot2 || null,
                      analysis1: analysisData.analysis1 || {},
                      analysis2: analysisData.analysis2 || {}
                    });
                  } else {
                    setComprehensiveData(null);
                  }
                }
              } catch (parseErr) {
                logError(parseErr, 'Market.loadLatestAnalysis.parse');
                logger.error('[Market] reasoning 내용 (처음 500자):', latest.reasoning?.substring(0, 500));
                setComprehensiveData(null);
              }
            } else {
              logger.warn('[Market] reasoning 필드가 없음:', latest);
              setComprehensiveData(null);
            }
          } else {
            logger.log('[Market] 종합 분석이 없음');
            setComprehensiveData(null);
          }
        } else if (activeTab === TabTypes.KODEX_200 || activeTab === TabTypes.INVERSE) {
          // 개별 ETF 일일 분석 조회
          const targetSymbol = activeTab === TabTypes.KODEX_200 ? ETFSymbols.KODEX_200 : ETFSymbols.KODEX_INVERSE;
          logger.log('[Market] 개별 ETF 분석 조회:', targetSymbol);
          
          // 모든 분석 타입 조회 (DAILY_AUTO, MANUAL 모두)
          const allHistory = await llmService.getDailyAnalysisHistory({
            symbol: targetSymbol,
            limit: 10  // 더 많이 가져와서 최신 것 찾기
          });
          
          logger.log('[Market] 전체 분석 조회 결과:', allHistory.length, '개');
          
          // analysis_type이 DAILY_AUTO 또는 MANUAL인 것만 필터링하고 최신 것 찾기
          const validHistory = allHistory.filter(d => 
            d.analysis_type === 'DAILY_AUTO' || d.analysis_type === 'MANUAL'
          ).sort((a, b) => {
            return new Date(b.created_at) - new Date(a.created_at);
          });
          
          logger.log('[Market] 유효한 분석:', validHistory.length, '개');
          
          if (validHistory.length > 0) {
            const latest = validHistory[0];
            logger.log('[Market] 최신 분석:', latest);
            
            // snapshot에서 분석 데이터 재구성
            if (latest.snapshot) {
              let analysisData = {};
              
              // reasoning 필드 파싱 (문자열 또는 객체일 수 있음)
              if (latest.reasoning) {
                try {
                  if (typeof latest.reasoning === 'string') {
                    // 문자열인 경우 JSON 파싱 시도
                    if (latest.reasoning.trim().startsWith('{')) {
                      analysisData = JSON.parse(latest.reasoning);
                    } else {
                      console.warn('[Market] reasoning이 JSON 형식이 아님:', latest.reasoning.substring(0, 100));
                    }
                  } else if (typeof latest.reasoning === 'object') {
                    // 이미 객체인 경우 그대로 사용
                    analysisData = latest.reasoning;
                  }
                } catch (e) {
                  console.error('[Market] 분석 데이터 파싱 실패:', e);
                  console.error('[Market] reasoning 내용 (처음 500자):', latest.reasoning?.substring(0, 500));
                  analysisData = {};
                }
              }
              
              console.log('[Market] 분석 데이터 설정:', {
                hasSnapshot: !!latest.snapshot,
                hasReasoning: !!latest.reasoning,
                reasoningType: typeof latest.reasoning,
                hasAnalysis: !!analysisData.market_condition || !!analysisData.trend_analysis,
                analysisKeys: Object.keys(analysisData),
                analysisSample: analysisData.market_condition ? analysisData.market_condition.substring(0, 100) : null
              });
              
              // dailyAnalysis 설정 (DailyAnalysisReport 컴포넌트가 기대하는 형식)
              setDailyAnalysis({
                snapshot: latest.snapshot,
                analysis: analysisData
              });
              
              // 스냅샷도 업데이트 (일일 분석의 스냅샷 사용)
              // 단, 이미 조회된 snapshot이 있으면 유지 (더 최신일 수 있음)
              if (!snapshot || !snapshot.price) {
                setSnapshot(latest.snapshot);
              }
              
              logger.log('[Market] 일일 분석 설정 완료:', {
                hasSnapshot: !!latest.snapshot,
                hasAnalysis: !!analysisData.market_condition || !!analysisData.trend_analysis,
                analysisKeys: Object.keys(analysisData),
                marketCondition: analysisData.market_condition ? '있음' : '없음',
                trendAnalysis: analysisData.trend_analysis ? '있음' : '없음',
                recommendation: analysisData.recommendation ? '있음' : '없음'
              });
            } else {
              logger.warn('[Market] snapshot 필드가 없음:', latest);
              setDailyAnalysis(null);
            }
          } else {
            logger.log('[Market] 유효한 분석이 없음');
            setDailyAnalysis(null);
          }
        }
      } catch (err) {
        logError(err, 'Market.loadLatestAnalysis');
        // 에러 발생 시에도 초기화
        if (activeTab === TabTypes.COMPREHENSIVE) {
          setComprehensiveData(null);
        } else {
          setDailyAnalysis(null);
        }
      }
    };

    // 탭 변경 시 자동으로 최신 분석 로드
    loadLatestAnalysis();
  }, [activeTab]);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">일단위 AI 전략 분석</h1>
      
      {/* 탭 메뉴 */}
      <div className="bg-white rounded-lg shadow mb-6">
        <div className="border-b border-gray-200">
          <nav className="flex -mb-px">
            <button
              onClick={() => setActiveTab('comprehensive')}
              className={`px-6 py-3 text-sm font-medium border-b-2 ${
                activeTab === 'comprehensive'
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              종합
            </button>
            <button
              onClick={() => setActiveTab('kodex200')}
              className={`px-6 py-3 text-sm font-medium border-b-2 ${
                activeTab === 'kodex200'
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              KODEX 200
            </button>
            <button
              onClick={() => setActiveTab('inverse')}
              className={`px-6 py-3 text-sm font-medium border-b-2 ${
                activeTab === 'inverse'
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              KODEX 200 인버스
            </button>
          </nav>
        </div>
      </div>

      {/* 종합 탭 */}
      {activeTab === 'comprehensive' && (
        <div>
          <div className="bg-white p-6 rounded-lg shadow mb-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold">종합 분석</h2>
              <button
                onClick={handleGenerateComprehensive}
                disabled={comprehensiveLoading}
                className="px-6 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 disabled:bg-gray-400 disabled:cursor-not-allowed"
              >
                {comprehensiveLoading ? '분석 중...' : '수동 생성하기'}
              </button>
            </div>
            <p className="text-sm text-gray-600 mb-4">
              KODEX 200과 KODEX 200 인버스를 비교하여 종합 거래 전략을 제시합니다.
            </p>
          </div>

          {comprehensiveLoading && (
            <div className="bg-white rounded-lg shadow p-6 mb-6">
              <div className="text-center py-8">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
                <p className="mt-4 text-gray-600">종합 분석을 생성하고 있습니다...</p>
              </div>
            </div>
          )}

          {comprehensiveData && (
            <ComprehensiveAnalysis comprehensiveData={comprehensiveData} />
          )}

          {!comprehensiveData && !comprehensiveLoading && (
            <div className="bg-white rounded-lg shadow p-6">
              <p className="text-gray-500 text-center py-8">
                "수동 생성하기" 버튼을 클릭하여 종합 분석을 생성하세요.
              </p>
            </div>
          )}
        </div>
      )}

      {/* KODEX 200 / 인버스 탭 */}
      {(activeTab === 'kodex200' || activeTab === 'inverse') && (
        <div>
      
      {/* 검색 폼 */}
      <div className="bg-white p-6 rounded-lg shadow mb-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              종목 코드
            </label>
            <input
              type="text"
              value={symbol}
              onChange={(e) => {
                const newSymbol = e.target.value;
                // 기존 구독 해제
                if (symbol && isRealtime) {
                  realtimeService.unsubscribe(symbol);
                }
                setSymbol(newSymbol);
                setIsRealtime(false);
              }}
              placeholder="예: 069500"
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              타임프레임
            </label>
            <select
              value={timeframe}
              onChange={(e) => setTimeframe(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            >
              {timeframes.map((tf) => (
                <option key={tf.value} value={tf.value}>
                  {tf.label}
                </option>
              ))}
            </select>
          </div>
          <div className="flex items-end gap-2">
            <button
              onClick={handleSearch}
              disabled={loading}
              className="flex-1 px-6 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {loading ? '조회 중...' : '조회'}
            </button>
            <button
              onClick={() => handleGenerateDailyAnalysis(symbol)}
              disabled={analysisLoading}
              className="px-6 py-2 bg-purple-500 text-white rounded-md hover:bg-purple-600 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {analysisLoading ? '분석 중...' : '수동 생성하기'}
            </button>
            {symbol && (
              <button
                onClick={handleRealtimeToggle}
                className={`px-4 py-2 rounded-md text-sm ${
                  isRealtime
                    ? 'bg-red-500 text-white hover:bg-red-600'
                    : 'bg-green-500 text-white hover:bg-green-600'
                }`}
              >
                {isRealtime ? '실시간 중지' : '실시간'}
              </button>
            )}
          </div>
        </div>

        {/* 캔들 조회 옵션 */}
        <div className="border-t border-gray-200 pt-4">
          <div className="flex items-center gap-4 mb-4">
            <label className="text-sm font-medium text-gray-700">조회 방식:</label>
            <div className="flex gap-4">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="radio"
                  name="queryMode"
                  value="limit"
                  checked={queryMode === 'limit'}
                  onChange={(e) => setQueryMode(e.target.value)}
                  className="w-4 h-4"
                />
                <span className="text-sm">일수/개수</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="radio"
                  name="queryMode"
                  value="dateRange"
                  checked={queryMode === 'dateRange'}
                  onChange={(e) => setQueryMode(e.target.value)}
                  className="w-4 h-4"
                />
                <span className="text-sm">날짜 범위</span>
              </label>
            </div>
          </div>

          {queryMode === 'limit' ? (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  표시할 개수
                </label>
                <input
                  type="number"
                  value={limit}
                  onChange={(e) => {
                    const newLimit = parseInt(e.target.value) || 240;
                    setLimit(newLimit);
                  }}
                  onBlur={() => {
                    // 포커스가 벗어날 때 즉시 조회
                    if (symbol && !loading) {
                      handleSearch();
                    }
                  }}
                  min="1"
                  max="10000"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md"
                  placeholder="240"
                />
                <p className="text-xs text-gray-500 mt-1">최신 N개 캔들 조회 (변경 후 조회 버튼 클릭 또는 Enter)</p>
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  시작일
                </label>
                <input
                  type="date"
                  value={startDate}
                  onChange={(e) => {
                    setStartDate(e.target.value);
                  }}
                  onBlur={() => {
                    // 포커스가 벗어날 때 즉시 조회
                    if (symbol && startDate && endDate && !loading) {
                      handleSearch();
                    }
                  }}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  종료일
                </label>
                <input
                  type="date"
                  value={endDate}
                  onChange={(e) => {
                    setEndDate(e.target.value);
                  }}
                  onBlur={() => {
                    // 포커스가 벗어날 때 즉시 조회
                    if (symbol && startDate && endDate && !loading) {
                      handleSearch();
                    }
                  }}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md"
                />
              </div>
            </div>
          )}
        </div>

        {error && (
          <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
            {error}
          </div>
        )}

        {isRealtime && (
          <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded text-green-700 text-sm">
            실시간 가격 업데이트가 활성화되었습니다.
          </div>
        )}
      </div>

      {/* 로딩 상태 */}
      {loading && (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="text-center py-8">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
            <p className="mt-4 text-gray-600">시장 데이터를 조회하고 있습니다...</p>
          </div>
        </div>
      )}

      {/* 현재가 정보 */}
      {!loading && price && price.output && (
        <div className="bg-white p-6 rounded-lg shadow mb-6">
          <h2 className="text-xl font-semibold mb-4">
            가격 정보 {isRealtime && <span className="text-sm text-green-600">(실시간)</span>}
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <p className="text-sm text-gray-500 mb-1">현재가</p>
              <p className="text-2xl font-bold text-blue-600">
                {parseFloat(price.output.stck_prpr || 0).toLocaleString()}원
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-500 mb-1">전일대비</p>
              <p className={`text-xl font-semibold ${
                parseFloat(price.output.prdy_vrss || 0) >= 0 ? 'text-red-600' : 'text-blue-600'
              }`}>
                {parseFloat(price.output.prdy_vrss || 0) >= 0 ? '+' : ''}
                {parseFloat(price.output.prdy_vrss || 0).toLocaleString()}원
              </p>
              <p className={`text-sm ${
                parseFloat(price.output.prdy_ctrt || 0) >= 0 ? 'text-red-600' : 'text-blue-600'
              }`}>
                {parseFloat(price.output.prdy_ctrt || 0) >= 0 ? '+' : ''}
                {parseFloat(price.output.prdy_ctrt || 0).toFixed(2)}%
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-500 mb-1">거래량</p>
              <p className="text-xl font-semibold">
                {parseInt(price.output.acml_vol || 0).toLocaleString()}
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-500 mb-1">고가/저가</p>
              <p className="text-lg">
                <span className="text-red-600">
                  {parseFloat(price.output.stck_hgpr || 0).toLocaleString()}
                </span>
                {' / '}
                <span className="text-blue-600">
                  {parseFloat(price.output.stck_lwpr || 0).toLocaleString()}
                </span>
              </p>
            </div>
          </div>
        </div>
      )}

      {/* 차트 및 스냅샷 */}
      {!loading && snapshot && (
        <div className="space-y-6">
          {/* 캔들 개수 및 분석 정보 표시 */}
          {candles.length > 0 && snapshot && (
            <div className="bg-blue-50 border border-blue-200 rounded p-3 text-sm text-blue-700 mb-4">
              <div className="flex items-center justify-between mb-3">
                <div>
                  표시 중인 캔들: <strong>{candles.length}개</strong>
                  {queryMode === 'limit' && ` (최신 ${limit}개 조회)`}
                  {queryMode === 'dateRange' && ` (${startDate} ~ ${endDate})`}
                </div>
              </div>
              
              {/* 통계 정보 */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs text-gray-600 mb-3">
                <div>
                  지지선: <strong className="text-green-600">{(snapshot.support || []).length}개</strong>
                </div>
                <div>
                  저항선: <strong className="text-red-600">{(snapshot.resistance || []).length}개</strong>
                </div>
                <div>
                  Order Block: <strong className="text-green-600">{(snapshot.order_blocks || []).filter(ob => ob.type === 'BULLISH').length}</strong> / <strong className="text-red-600">{(snapshot.order_blocks || []).filter(ob => ob.type === 'BEARISH').length}</strong>
                </div>
                <div>
                  FVG: <strong className="text-purple-600">{(snapshot.fvg_zones || []).length}개</strong>
                  {(snapshot.fvg_zones || []).filter(fvg => !fvg.filled).length > 0 && (
                    <span className="text-purple-800"> (미채움: {(snapshot.fvg_zones || []).filter(fvg => !fvg.filled).length}개)</span>
                  )}
                </div>
              </div>
              
              {/* 표시 옵션 토글 */}
              <div className="border-t border-blue-200 pt-3 mt-3">
                <div className="text-xs font-semibold text-blue-800 mb-2">차트 표시 옵션</div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {/* 지지선 토글 */}
                  <label className="flex items-center justify-between cursor-pointer">
                    <span className="text-xs text-gray-700">지지선</span>
                    <button
                      type="button"
                      onClick={() => setShowSupport(!showSupport)}
                      className={`relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${
                        showSupport ? 'bg-green-500' : 'bg-gray-300'
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          showSupport ? 'translate-x-5' : 'translate-x-1'
                        }`}
                      />
                    </button>
                  </label>
                  
                  {/* 저항선 토글 */}
                  <label className="flex items-center justify-between cursor-pointer">
                    <span className="text-xs text-gray-700">저항선</span>
                    <button
                      type="button"
                      onClick={() => setShowResistance(!showResistance)}
                      className={`relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${
                        showResistance ? 'bg-red-500' : 'bg-gray-300'
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          showResistance ? 'translate-x-5' : 'translate-x-1'
                        }`}
                      />
                    </button>
                  </label>
                  
                  {/* Order Block 토글 */}
                  <label className="flex items-center justify-between cursor-pointer">
                    <span className="text-xs text-gray-700">Order Block</span>
                    <button
                      type="button"
                      onClick={() => setShowOrderBlocks(!showOrderBlocks)}
                      className={`relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${
                        showOrderBlocks ? 'bg-blue-500' : 'bg-gray-300'
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          showOrderBlocks ? 'translate-x-5' : 'translate-x-1'
                        }`}
                      />
                    </button>
                  </label>
                  
                  {/* FVG 토글 */}
                  <label className="flex items-center justify-between cursor-pointer">
                    <span className="text-xs text-gray-700">FVG</span>
                    <button
                      type="button"
                      onClick={() => setShowFVG(!showFVG)}
                      className={`relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${
                        showFVG ? 'bg-purple-500' : 'bg-gray-300'
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          showFVG ? 'translate-x-5' : 'translate-x-1'
                        }`}
                      />
                    </button>
                  </label>
                </div>
              </div>
            </div>
          )}
          
          {/* 캔들 차트 */}
          {candles.length > 0 && (
            <CandleChart 
              key={`chart-${candles.length}-${timeframe}-${limit}-${startDate}-${endDate}`}
              candles={candles} 
              timeframe={timeframe}
              orderBlocks={showOrderBlocks ? (snapshot.order_blocks || []) : []}
              fvgZones={showFVG ? (snapshot.fvg_zones || []) : []}
              support={showSupport ? (snapshot.support || []) : []}
              resistance={showResistance ? (snapshot.resistance || []) : []}
              swingPoints={snapshot.swing_points || []}
              height={1200}
            />
          )}

          {/* 일일 분석 리포트 */}
          {dailyAnalysis && snapshot && (
            <DailyAnalysisReport
              analysis={dailyAnalysis.analysis}
              snapshot={snapshot}
              symbol={symbol}
            />
          )}

          {/* Market Snapshot */}
          <MarketSnapshot snapshot={snapshot} loading={false} />
        </div>
      )}

      {!loading && !price && !error && activeTab !== 'comprehensive' && (
        <div className="bg-white rounded-lg shadow p-6">
          <p className="text-gray-500 text-center py-8">
            종목 코드를 입력하고 조회해주세요.
          </p>
        </div>
      )}
        </div>
      )}
    </div>
  );
};

export default Market;

