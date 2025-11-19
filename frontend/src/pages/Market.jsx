import { useEffect, useRef, useState } from "react";
import CandleChart from "../components/CandleChart";
import ComprehensiveAnalysis from "../components/ComprehensiveAnalysis";
import DailyAnalysisReport from "../components/DailyAnalysisReport";
import MarketSnapshot from "../components/MarketSnapshot";
import {
  DEFAULT_LIMIT,
  DEFAULT_TIMEFRAME,
  ETFSymbols,
  QueryModes,
  Timeframes,
} from "../constants";
import { llmService } from "../services/llm";
import { marketService } from "../services/market";
import { realtimeService } from "../services/realtime";
import { handleApiError, logError } from "../utils/errorHandler";
import { logger } from "../utils/logger";

const Market = () => {
  // 종합 분석 섹션 확장/축소 상태
  const [isComprehensiveExpanded, setIsComprehensiveExpanded] = useState(false);

  // 설정 모달 상태
  const [isSettingsModalOpen, setIsSettingsModalOpen] = useState(false);

  // WebSocket 연결 상태
  const [wsConnectionStatus, setWsConnectionStatus] = useState("disconnected"); // 'connected', 'disconnected', 'reconnecting'

  // 두 ETF 데이터를 동시에 관리
  const [timeframe, setTimeframe] = useState(DEFAULT_TIMEFRAME);

  // KODEX200 데이터
  const [kodex200Data, setKodex200Data] = useState({
    symbol: ETFSymbols.KODEX_200,
    price: null,
    snapshot: null,
    candles: [],
    loading: false,
    isRealtime: false,
    error: null,
    dailyAnalysis: null,
    lastUpdateTime: null,
  });

  // KODEX200 인버스 데이터
  const [inverseData, setInverseData] = useState({
    symbol: ETFSymbols.KODEX_INVERSE,
    price: null,
    snapshot: null,
    candles: [],
    loading: false,
    isRealtime: false,
    error: null,
    dailyAnalysis: null,
    lastUpdateTime: null,
  });

  const priceUpdateRef = useRef(null);
  const kodex200CandlesRef = useRef([]);
  const inverseCandlesRef = useRef([]);
  const kodex200IsRealtimeRef = useRef(false);
  const inverseIsRealtimeRef = useRef(false);

  // 종합 분석 데이터
  const [comprehensiveData, setComprehensiveData] = useState(null);
  const [comprehensiveLoading, setComprehensiveLoading] = useState(false);

  // 일일 분석 생성 로딩 상태
  const [analysisLoading, setAnalysisLoading] = useState({
    kodex200: false,
    inverse: false,
  });

  // 캔들 조회 옵션
  const [queryMode, setQueryMode] = useState(QueryModes.LIMIT);
  const [limit, setLimit] = useState(DEFAULT_LIMIT);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  // 차트 표시 옵션
  const [showOrderBlocks, setShowOrderBlocks] = useState(true);
  const [showFVG, setShowFVG] = useState(true);
  const [showSupport, setShowSupport] = useState(true);
  const [showResistance, setShowResistance] = useState(true);

  const timeframes = [
    { value: Timeframes.ONE_MIN, label: "1분" },
    { value: Timeframes.FIVE_MIN, label: "5분" },
    { value: Timeframes.FIFTEEN_MIN, label: "15분" },
    { value: Timeframes.ONE_HOUR, label: "1시간" },
    { value: Timeframes.FOUR_HOUR, label: "4시간" },
    { value: Timeframes.ONE_DAY, label: "일봉" },
    { value: Timeframes.ONE_WEEK, label: "주봉" },
  ];

  // 오늘 날짜를 기본 종료일로 설정
  useEffect(() => {
    const today = new Date();
    const todayStr = today.toISOString().split("T")[0];
    setEndDate(todayStr);

    // 시작일은 30일 전으로 설정
    const thirtyDaysAgo = new Date(today);
    thirtyDaysAgo.setDate(today.getDate() - 30);
    const startStr = thirtyDaysAgo.toISOString().split("T")[0];
    setStartDate(startStr);
  }, []);

  // 실시간 가격 업데이트 핸들러 (두 ETF 모두 처리)
  const updateCandlesForSymbol = (
    symbol,
    priceData,
    candlesRef,
    isRealtimeRef,
    setCandles
  ) => {
    const currentCandles = candlesRef.current;
    const currentIsRealtime = isRealtimeRef.current;

    if (currentCandles.length > 0 && currentIsRealtime) {
      const now = new Date();
      const todayStr = now.toISOString().split("T")[0];

      setCandles((prevCandles) => {
        // 이전 캔들들의 참조를 유지하고 마지막 캔지만 새 객체로 교체
        const lastCandle = prevCandles[prevCandles.length - 1];

        if (lastCandle) {
          const candleDate = new Date(lastCandle.timestamp);
          const candleDateStr = candleDate.toISOString().split("T")[0];

          let isTodayCandle = false;
          if (timeframe === "1d") {
            isTodayCandle = candleDateStr === todayStr;
          } else {
            isTodayCandle = candleDateStr === todayStr;
          }

          if (isTodayCandle) {
            const currentPrice =
              parseFloat(priceData.current_price) ||
              parseFloat(lastCandle.close);
            const volume =
              parseFloat(priceData.volume) || parseFloat(lastCandle.volume);
            const high =
              parseFloat(priceData.high) || parseFloat(lastCandle.high);
            const low = parseFloat(priceData.low) || parseFloat(lastCandle.low);
            const open =
              parseFloat(priceData.open) || parseFloat(lastCandle.open);

            const updatedHigh = Math.max(
              parseFloat(lastCandle.high),
              currentPrice,
              high
            );
            const updatedLow = Math.min(
              parseFloat(lastCandle.low),
              currentPrice,
              low
            );

            // 실시간 업데이트 시 마지막 캔지만 새 객체로 교체하고, 이전 캔들들은 참조 유지
            // RSI/MACD 등 기술 지표는 실시간 데이터에 없으므로 기존 값 유지
            const updatedLastCandle = {
              ...lastCandle,
              close: currentPrice,
              high: updatedHigh,
              low: updatedLow,
              open: open || lastCandle.open,
              volume: volume,
              // 기술 지표 값은 실시간 데이터에 없으므로 기존 값 유지
              rsi_14: lastCandle.rsi_14,
              macd_line: lastCandle.macd_line,
              macd_signal: lastCandle.macd_signal,
              macd_histogram: lastCandle.macd_histogram,
              ema_10: lastCandle.ema_10,
              ema_20: lastCandle.ema_20,
              ema_50: lastCandle.ema_50,
              bb_upper: lastCandle.bb_upper,
              bb_middle: lastCandle.bb_middle,
              bb_lower: lastCandle.bb_lower,
            };

            // 이전 캔들들은 참조를 유지하고 마지막 캔지만 교체
            const updatedCandles = [
              ...prevCandles.slice(0, -1),
              updatedLastCandle,
            ];

            candlesRef.current = updatedCandles;
            return updatedCandles;
          }
        }

        return prevCandles;
      });
    }
  };

  useEffect(() => {
    realtimeService.connect();

    priceUpdateRef.current = (priceData) => {
      const priceObj = {
        output: {
          stck_prpr: priceData.current_price?.toString(),
          prdy_vrss: priceData.change?.toString(),
          prdy_ctrt: priceData.change_rate?.toString(),
          acml_vol: priceData.volume?.toString(),
          stck_hgpr: priceData.high?.toString(),
          stck_lwpr: priceData.low?.toString(),
          stck_oprc: priceData.open?.toString(),
        },
      };

      if (priceData.symbol === ETFSymbols.KODEX_200) {
        setKodex200Data((prev) => ({
          ...prev,
          price: priceObj,
          lastUpdateTime: new Date(),
        }));
        updateCandlesForSymbol(
          ETFSymbols.KODEX_200,
          priceData,
          kodex200CandlesRef,
          kodex200IsRealtimeRef,
          (updater) =>
            setKodex200Data((prev) => ({
              ...prev,
              candles:
                typeof updater === "function" ? updater(prev.candles) : updater,
            }))
        );
      } else if (priceData.symbol === ETFSymbols.KODEX_INVERSE) {
        setInverseData((prev) => ({
          ...prev,
          price: priceObj,
          lastUpdateTime: new Date(),
        }));
        updateCandlesForSymbol(
          ETFSymbols.KODEX_INVERSE,
          priceData,
          inverseCandlesRef,
          inverseIsRealtimeRef,
          (updater) =>
            setInverseData((prev) => ({
              ...prev,
              candles:
                typeof updater === "function" ? updater(prev.candles) : updater,
            }))
        );
      }
    };

    realtimeService.on("price_update", priceUpdateRef.current);

    const handleInitialData = (data) => {
      if (data[ETFSymbols.KODEX_200]) {
        const priceData = data[ETFSymbols.KODEX_200];
        setKodex200Data((prev) => ({
          ...prev,
          price: {
            output: {
              stck_prpr: priceData.current_price?.toString(),
              prdy_vrss: priceData.change?.toString(),
              prdy_ctrt: priceData.change_rate?.toString(),
              acml_vol: priceData.volume?.toString(),
              stck_hgpr: priceData.high?.toString(),
              stck_lwpr: priceData.low?.toString(),
              stck_oprc: priceData.open?.toString(),
            },
          },
          lastUpdateTime: new Date(),
        }));
      }
      if (data[ETFSymbols.KODEX_INVERSE]) {
        const priceData = data[ETFSymbols.KODEX_INVERSE];
        setInverseData((prev) => ({
          ...prev,
          price: {
            output: {
              stck_prpr: priceData.current_price?.toString(),
              prdy_vrss: priceData.change?.toString(),
              prdy_ctrt: priceData.change_rate?.toString(),
              acml_vol: priceData.volume?.toString(),
              stck_hgpr: priceData.high?.toString(),
              stck_lwpr: priceData.low?.toString(),
              stck_oprc: priceData.open?.toString(),
            },
          },
          lastUpdateTime: new Date(),
        }));
      }
    };

    realtimeService.on("initial_data", handleInitialData);

    return () => {
      if (priceUpdateRef.current) {
        realtimeService.off("price_update", priceUpdateRef.current);
      }
      realtimeService.off("initial_data", handleInitialData);
      realtimeService.unsubscribe(ETFSymbols.KODEX_200);
      realtimeService.unsubscribe(ETFSymbols.KODEX_INVERSE);
    };
  }, [timeframe]);

  // WebSocket 연결 상태 이벤트 리스너
  useEffect(() => {
    const handleConnected = () => setWsConnectionStatus("connected");
    const handleDisconnected = () => setWsConnectionStatus("reconnecting");

    realtimeService.on("connected", handleConnected);
    realtimeService.on("disconnected", handleDisconnected);

    return () => {
      realtimeService.off("connected", handleConnected);
      realtimeService.off("disconnected", handleDisconnected);
    };
  }, []);

  // candles와 isRealtime ref 업데이트
  useEffect(() => {
    kodex200CandlesRef.current = kodex200Data.candles;
  }, [kodex200Data.candles]);

  useEffect(() => {
    inverseCandlesRef.current = inverseData.candles;
  }, [inverseData.candles]);

  useEffect(() => {
    kodex200IsRealtimeRef.current = kodex200Data.isRealtime;
  }, [kodex200Data.isRealtime]);

  useEffect(() => {
    inverseIsRealtimeRef.current = inverseData.isRealtime;
  }, [inverseData.isRealtime]);

  // 두 ETF 모두 조회하는 함수
  const handleSearch = async (targetSymbol = null) => {
    const symbols = targetSymbol
      ? [targetSymbol]
      : [ETFSymbols.KODEX_200, ETFSymbols.KODEX_INVERSE];

    // 날짜 범위 모드일 때 검증
    if (queryMode === QueryModes.DATE_RANGE) {
      if (!startDate || !endDate) {
        const errorMsg = "시작일과 종료일을 모두 입력해주세요.";
        symbols.forEach((sym) => {
          if (sym === ETFSymbols.KODEX_200) {
            setKodex200Data((prev) => ({ ...prev, error: errorMsg }));
          } else {
            setInverseData((prev) => ({ ...prev, error: errorMsg }));
          }
        });
        return;
      }
      if (new Date(startDate) > new Date(endDate)) {
        const errorMsg = "시작일은 종료일보다 이전이어야 합니다.";
        symbols.forEach((sym) => {
          if (sym === ETFSymbols.KODEX_200) {
            setKodex200Data((prev) => ({ ...prev, error: errorMsg }));
          } else {
            setInverseData((prev) => ({ ...prev, error: errorMsg }));
          }
        });
        return;
      }
    }

    // 로딩 상태 설정
    symbols.forEach((sym) => {
      if (sym === ETFSymbols.KODEX_200) {
        setKodex200Data((prev) => ({ ...prev, loading: true, error: null }));
      } else {
        setInverseData((prev) => ({ ...prev, loading: true, error: null }));
      }
    });

    try {
      // 캔들 조회 옵션 구성
      let candleOptions = {};

      if (queryMode === QueryModes.LIMIT) {
        candleOptions.limit = limit;
        candleOptions.order = "desc";
      } else if (queryMode === QueryModes.DATE_RANGE) {
        candleOptions.start_date = `${startDate}T00:00:00`;
        candleOptions.end_date = `${endDate}T23:59:59`;
        candleOptions.order = "asc";
      }

      // 병렬로 두 ETF 모두 조회
      const promises = symbols.map(async (sym) => {
        const [priceData, snapshotData, candlesData] = await Promise.all([
          marketService.getCurrentPrice(sym),
          marketService.getSnapshot(sym, timeframe, 200),
          marketService.getCandles(sym, timeframe, candleOptions),
        ]);

        const sortedCandles = (candlesData.candles || []).sort((a, b) => {
          return new Date(a.timestamp) - new Date(b.timestamp);
        });

        return { symbol: sym, priceData, snapshotData, sortedCandles };
      });

      const results = await Promise.all(promises);

      results.forEach(
        ({ symbol: sym, priceData, snapshotData, sortedCandles }) => {
          if (sym === ETFSymbols.KODEX_200) {
            setKodex200Data((prev) => ({
              ...prev,
              price: priceData,
              snapshot: snapshotData,
              candles: sortedCandles,
              loading: false,
              lastUpdateTime: new Date(),
            }));
            kodex200CandlesRef.current = sortedCandles;
          } else {
            setInverseData((prev) => ({
              ...prev,
              price: priceData,
              snapshot: snapshotData,
              candles: sortedCandles,
              loading: false,
              lastUpdateTime: new Date(),
            }));
            inverseCandlesRef.current = sortedCandles;
          }
        }
      );
    } catch (err) {
      logError(err, "Market.handleSearch");
      const errorMsg = handleApiError(err);
      symbols.forEach((sym) => {
        if (sym === ETFSymbols.KODEX_200) {
          setKodex200Data((prev) => ({
            ...prev,
            error: errorMsg,
            loading: false,
            price: null,
            snapshot: null,
            candles: [],
          }));
        } else {
          setInverseData((prev) => ({
            ...prev,
            error: errorMsg,
            loading: false,
            price: null,
            snapshot: null,
            candles: [],
          }));
        }
      });
    }
  };

  // 타임프레임 변경 시 자동 조회 (이미 데이터가 있을 때만)
  useEffect(() => {
    if (
      (kodex200Data.snapshot || inverseData.snapshot) &&
      !kodex200Data.loading &&
      !inverseData.loading
    ) {
      handleSearch();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [timeframe]);

  // limit, startDate, endDate 변경 시 자동 조회 (이미 데이터가 있을 때만)
  useEffect(() => {
    if (
      (kodex200Data.snapshot || inverseData.snapshot) &&
      !kodex200Data.loading &&
      !inverseData.loading &&
      (kodex200Data.candles.length > 0 || inverseData.candles.length > 0)
    ) {
      const timer = setTimeout(() => {
        handleSearch();
      }, 500);

      return () => clearTimeout(timer);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [limit, startDate, endDate, queryMode]);

  // 실시간 토글 함수 (두 ETF 모두 처리)
  const handleRealtimeToggle = (symbol) => {
    if (symbol === ETFSymbols.KODEX_200) {
      if (kodex200Data.isRealtime) {
        realtimeService.unsubscribe(symbol);
        setKodex200Data((prev) => ({ ...prev, isRealtime: false }));
      } else {
        realtimeService.subscribe(symbol);
        setKodex200Data((prev) => ({ ...prev, isRealtime: true }));
      }
    } else if (symbol === ETFSymbols.KODEX_INVERSE) {
      if (inverseData.isRealtime) {
        realtimeService.unsubscribe(symbol);
        setInverseData((prev) => ({ ...prev, isRealtime: false }));
      } else {
        realtimeService.subscribe(symbol);
        setInverseData((prev) => ({ ...prev, isRealtime: true }));
      }
    }
  };

  // 컴포넌트 마운트 시 초기 데이터 로드
  useEffect(() => {
    handleSearch();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // 초기 로드만

  // 종합 분석 생성
  const handleGenerateComprehensive = async () => {
    setComprehensiveLoading(true);
    try {
      const result = await llmService.generateComprehensiveAnalysis({
        symbol1: ETFSymbols.KODEX_200,
        symbol2: ETFSymbols.KODEX_INVERSE,
        limit: 240,
      });
      setComprehensiveData(result);
    } catch (err) {
      logError(err, "Market.handleGenerateComprehensive");
    } finally {
      setComprehensiveLoading(false);
    }
  };

  // 일일 분석 생성
  const handleGenerateDailyAnalysis = async (targetSymbol) => {
    const isKodex200 = targetSymbol === ETFSymbols.KODEX_200;

    if (isKodex200) {
      setAnalysisLoading((prev) => ({ ...prev, kodex200: true }));
    } else {
      setAnalysisLoading((prev) => ({ ...prev, inverse: true }));
    }

    try {
      const result = await llmService.generateDailyAnalysis({
        symbol: targetSymbol,
        limit: 240,
      });
      logger.log("[Market] 일일 분석 생성 결과:", result);

      const dailyAnalysisData = {
        snapshot: result.snapshot,
        analysis: result.analysis || {},
      };

      if (isKodex200) {
        setKodex200Data((prev) => ({
          ...prev,
          dailyAnalysis: dailyAnalysisData,
          snapshot: result.snapshot || prev.snapshot,
        }));
      } else {
        setInverseData((prev) => ({
          ...prev,
          dailyAnalysis: dailyAnalysisData,
          snapshot: result.snapshot || prev.snapshot,
        }));
      }
    } catch (err) {
      logError(err, "Market.handleGenerateDailyAnalysis");
    } finally {
      if (isKodex200) {
        setAnalysisLoading((prev) => ({ ...prev, kodex200: false }));
      } else {
        setAnalysisLoading((prev) => ({ ...prev, inverse: false }));
      }
    }
  };

  // 최신 분석 리포트 자동 로드 (종합 분석 + 두 ETF 분석 모두)
  useEffect(() => {
    const loadLatestAnalysis = async () => {
      try {
        logger.log("[Market] 최신 분석 리포트 로드 시작");

        // 종합 분석 조회
        try {
          // 종합 분석 조회 (symbol 파라미터 없이 analysis_type만으로 조회)
          const history = await llmService.getDailyAnalysisHistory({
            analysis_type: "COMPREHENSIVE",
            limit: 10, // 더 많이 가져와서 최신 것 찾기
          });

          logger.log("[Market] 종합 분석 조회 결과:", history.length, "개");

          if (history.length > 0) {
            // 최신 것 찾기 (created_at 기준)
            const latest = history.sort((a, b) => {
              return new Date(b.created_at) - new Date(a.created_at);
            })[0];

            logger.log("[Market] 최신 종합 분석:", latest);

            // reasoning에서 종합 분석 데이터 파싱
            if (latest.reasoning) {
              try {
                let analysisData = {};

                // reasoning이 문자열인지 객체인지 확인
                if (typeof latest.reasoning === "string") {
                  if (latest.reasoning.trim().startsWith("{")) {
                    analysisData = JSON.parse(latest.reasoning);
                  } else {
                    logger.warn(
                      "[Market] reasoning이 JSON 형식이 아님:",
                      latest.reasoning.substring(0, 100)
                    );
                  }
                } else if (typeof latest.reasoning === "object") {
                  analysisData = latest.reasoning;
                }

                logger.log("[Market] 파싱된 종합 분석 데이터:", {
                  reasoningType: typeof latest.reasoning,
                  hasComprehensiveAnalysis:
                    !!analysisData.comprehensive_analysis,
                  hasAnalysis1: !!analysisData.analysis1,
                  hasAnalysis2: !!analysisData.analysis2,
                  analysis1Keys: analysisData.analysis1
                    ? Object.keys(analysisData.analysis1)
                    : [],
                  analysis2Keys: analysisData.analysis2
                    ? Object.keys(analysisData.analysis2)
                    : [],
                });

                // 종합 분석 형식으로 변환
                if (analysisData.comprehensive_analysis) {
                  const comprehensiveDataObj = {
                    comprehensive_analysis: analysisData.comprehensive_analysis,
                    snapshot1:
                      analysisData.snapshot1 ||
                      latest.snapshot?.snapshot1 ||
                      null,
                    snapshot2:
                      analysisData.snapshot2 ||
                      latest.snapshot?.snapshot2 ||
                      null,
                    analysis1: analysisData.analysis1 || null,
                    analysis2: analysisData.analysis2 || null,
                  };

                  logger.log("[Market] 종합 분석 데이터 설정:", {
                    hasComprehensive:
                      !!comprehensiveDataObj.comprehensive_analysis,
                    hasSnapshot1: !!comprehensiveDataObj.snapshot1,
                    hasSnapshot2: !!comprehensiveDataObj.snapshot2,
                    hasAnalysis1: !!comprehensiveDataObj.analysis1,
                    hasAnalysis2: !!comprehensiveDataObj.analysis2,
                    analysis1Keys: comprehensiveDataObj.analysis1
                      ? Object.keys(comprehensiveDataObj.analysis1)
                      : [],
                    analysis2Keys: comprehensiveDataObj.analysis2
                      ? Object.keys(comprehensiveDataObj.analysis2)
                      : [],
                    analysis1Content: comprehensiveDataObj.analysis1,
                    analysis2Content: comprehensiveDataObj.analysis2,
                  });

                  // analysis1, analysis2가 없으면 개별 ETF 분석을 별도로 조회
                  if (
                    !comprehensiveDataObj.analysis1 ||
                    Object.keys(comprehensiveDataObj.analysis1).length === 0
                  ) {
                    logger.warn(
                      "[Market] analysis1이 없음, 개별 분석 조회 시도"
                    );
                    try {
                      const kodex200History =
                        await llmService.getDailyAnalysisHistory({
                          symbol: ETFSymbols.KODEX_200,
                          limit: 1,
                        });
                      const kodex200Latest = kodex200History
                        .filter(
                          (d) =>
                            d.analysis_type === "DAILY_AUTO" ||
                            d.analysis_type === "MANUAL"
                        )
                        .sort(
                          (a, b) =>
                            new Date(b.created_at) - new Date(a.created_at)
                        )[0];

                      if (kodex200Latest && kodex200Latest.reasoning) {
                        try {
                          const parsed =
                            typeof kodex200Latest.reasoning === "string"
                              ? JSON.parse(kodex200Latest.reasoning)
                              : kodex200Latest.reasoning;
                          if (parsed && Object.keys(parsed).length > 0) {
                            comprehensiveDataObj.analysis1 = parsed;
                            if (
                              !comprehensiveDataObj.snapshot1 &&
                              kodex200Latest.snapshot
                            ) {
                              comprehensiveDataObj.snapshot1 =
                                kodex200Latest.snapshot;
                            }
                            logger.log("[Market] analysis1 개별 조회 성공");
                          }
                        } catch (e) {
                          logError(
                            e,
                            "Market.loadLatestAnalysis.analysis1.parse"
                          );
                        }
                      }
                    } catch (e) {
                      logError(e, "Market.loadLatestAnalysis.analysis1.fetch");
                    }

                    if (
                      !comprehensiveDataObj.analysis1 ||
                      Object.keys(comprehensiveDataObj.analysis1).length === 0
                    ) {
                      comprehensiveDataObj.analysis1 = {};
                    }
                  }

                  if (
                    !comprehensiveDataObj.analysis2 ||
                    Object.keys(comprehensiveDataObj.analysis2).length === 0
                  ) {
                    logger.warn(
                      "[Market] analysis2가 없음, 개별 분석 조회 시도"
                    );
                    try {
                      const inverseHistory =
                        await llmService.getDailyAnalysisHistory({
                          symbol: ETFSymbols.KODEX_INVERSE,
                          limit: 1,
                        });
                      const inverseLatest = inverseHistory
                        .filter(
                          (d) =>
                            d.analysis_type === "DAILY_AUTO" ||
                            d.analysis_type === "MANUAL"
                        )
                        .sort(
                          (a, b) =>
                            new Date(b.created_at) - new Date(a.created_at)
                        )[0];

                      if (inverseLatest && inverseLatest.reasoning) {
                        try {
                          const parsed =
                            typeof inverseLatest.reasoning === "string"
                              ? JSON.parse(inverseLatest.reasoning)
                              : inverseLatest.reasoning;
                          if (parsed && Object.keys(parsed).length > 0) {
                            comprehensiveDataObj.analysis2 = parsed;
                            if (
                              !comprehensiveDataObj.snapshot2 &&
                              inverseLatest.snapshot
                            ) {
                              comprehensiveDataObj.snapshot2 =
                                inverseLatest.snapshot;
                            }
                            logger.log("[Market] analysis2 개별 조회 성공");
                          }
                        } catch (e) {
                          logError(
                            e,
                            "Market.loadLatestAnalysis.analysis2.parse"
                          );
                        }
                      }
                    } catch (e) {
                      logError(e, "Market.loadLatestAnalysis.analysis2.fetch");
                    }

                    if (
                      !comprehensiveDataObj.analysis2 ||
                      Object.keys(comprehensiveDataObj.analysis2).length === 0
                    ) {
                      comprehensiveDataObj.analysis2 = {};
                    }
                  }

                  setComprehensiveData(comprehensiveDataObj);
                  logger.log("[Market] 종합 분석 데이터 설정 완료:", {
                    hasAnalysis1:
                      !!comprehensiveDataObj.analysis1 &&
                      Object.keys(comprehensiveDataObj.analysis1).length > 0,
                    hasAnalysis2:
                      !!comprehensiveDataObj.analysis2 &&
                      Object.keys(comprehensiveDataObj.analysis2).length > 0,
                    analysis1Keys: comprehensiveDataObj.analysis1
                      ? Object.keys(comprehensiveDataObj.analysis1)
                      : [],
                    analysis2Keys: comprehensiveDataObj.analysis2
                      ? Object.keys(comprehensiveDataObj.analysis2)
                      : [],
                  });
                } else {
                  logger.warn(
                    "[Market] comprehensive_analysis 필드가 없음:",
                    analysisData
                  );
                  // analysisData 자체가 comprehensive_analysis 형식일 수도 있음
                  if (
                    analysisData.allocation ||
                    analysisData.market_condition
                  ) {
                    logger.log(
                      "[Market] analysisData가 comprehensive_analysis 형식으로 보임, 재구성 시도"
                    );
                    setComprehensiveData({
                      comprehensive_analysis: analysisData,
                      snapshot1: latest.snapshot?.snapshot1 || null,
                      snapshot2: latest.snapshot?.snapshot2 || null,
                      analysis1: analysisData.analysis1 || {},
                      analysis2: analysisData.analysis2 || {},
                    });
                  } else {
                    setComprehensiveData(null);
                  }
                }
              } catch (parseErr) {
                logError(parseErr, "Market.loadLatestAnalysis.parse");
                logger.error(
                  "[Market] reasoning 내용 (처음 500자):",
                  latest.reasoning?.substring(0, 500)
                );
                setComprehensiveData(null);
              }
            } else {
              logger.warn("[Market] reasoning 필드가 없음:", latest);
              setComprehensiveData(null);
            }
          } else {
            logger.log("[Market] 종합 분석이 없음");
            setComprehensiveData(null);
          }
        } catch (err) {
          logError(err, "Market.loadLatestAnalysis.comprehensive");
        }

        // 두 ETF 개별 분석 조회
        const loadETFAnalysis = async (symbol, isKodex200) => {
          try {
            logger.log("[Market] 개별 ETF 분석 조회:", symbol);

            const allHistory = await llmService.getDailyAnalysisHistory({
              symbol: symbol,
              limit: 10,
            });

            const validHistory = allHistory
              .filter(
                (d) =>
                  d.analysis_type === "DAILY_AUTO" ||
                  d.analysis_type === "MANUAL"
              )
              .sort((a, b) => {
                return new Date(b.created_at) - new Date(a.created_at);
              });

            if (validHistory.length > 0) {
              const latest = validHistory[0];

              if (latest.snapshot) {
                let analysisData = {};

                if (latest.reasoning) {
                  try {
                    if (typeof latest.reasoning === "string") {
                      if (latest.reasoning.trim().startsWith("{")) {
                        analysisData = JSON.parse(latest.reasoning);
                      }
                    } else if (typeof latest.reasoning === "object") {
                      analysisData = latest.reasoning;
                    }
                  } catch (e) {
                    logError(e, "Market.loadLatestAnalysis.parse");
                    analysisData = {};
                  }
                }

                const dailyAnalysisData = {
                  snapshot: latest.snapshot,
                  analysis: analysisData,
                };

                if (isKodex200) {
                  setKodex200Data((prev) => ({
                    ...prev,
                    dailyAnalysis: dailyAnalysisData,
                    snapshot: latest.snapshot || prev.snapshot,
                  }));
                } else {
                  setInverseData((prev) => ({
                    ...prev,
                    dailyAnalysis: dailyAnalysisData,
                    snapshot: latest.snapshot || prev.snapshot,
                  }));
                }
              }
            }
          } catch (err) {
            logError(
              err,
              `Market.loadLatestAnalysis.${isKodex200 ? "kodex200" : "inverse"}`
            );
          }
        };

        // 두 ETF 분석 병렬 로드
        await Promise.all([
          loadETFAnalysis(ETFSymbols.KODEX_200, true),
          loadETFAnalysis(ETFSymbols.KODEX_INVERSE, false),
        ]);
      } catch (err) {
        logError(err, "Market.loadLatestAnalysis");
      }
    };

    // 컴포넌트 마운트 시 자동으로 최신 분석 로드
    loadLatestAnalysis();
  }, []);

  // ETF 섹션 렌더링 헬퍼 함수
  const renderETFSection = (data, symbol, symbolName) => {
    const isKodex200 = symbol === ETFSymbols.KODEX_200;

    return (
      <div className="flex-1 flex flex-col">
        <div className="bg-black border border-gray-800 rounded-lg shadow p-6 mb-6 flex-1 flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-white">{symbolName}</h2>
            <div className="flex gap-2">
              <button
                onClick={() => handleGenerateDailyAnalysis(symbol)}
                disabled={
                  isKodex200
                    ? analysisLoading.kodex200
                    : analysisLoading.inverse
                }
                className="px-4 py-2 bg-purple-600 text-white rounded-md hover:bg-purple-700 disabled:bg-gray-800 disabled:cursor-not-allowed text-sm"
              >
                {(
                  isKodex200
                    ? analysisLoading.kodex200
                    : analysisLoading.inverse
                )
                  ? "분석 중..."
                  : "수동 생성하기"}
              </button>
              <button
                onClick={() => handleRealtimeToggle(symbol)}
                className={`px-4 py-2 rounded-md text-sm ${
                  data.isRealtime
                    ? "bg-red-600 text-white hover:bg-red-700"
                    : "bg-green-600 text-white hover:bg-green-700"
                }`}
              >
                {data.isRealtime ? "실시간 중지" : "실시간"}
              </button>
            </div>
          </div>

          {data.error && (
            <div className="mb-4 p-3 bg-red-900 border border-red-700 rounded text-red-200 text-sm">
              {data.error}
            </div>
          )}

          {data.isRealtime && (
            <div className="mb-4 p-3 bg-green-900 border border-green-700 rounded text-green-200 text-sm">
              실시간 가격 업데이트가 활성화되었습니다.
            </div>
          )}

          {data.loading && (
            <div className="text-center py-8">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
              <p className="mt-4 text-gray-300">
                시장 데이터를 조회하고 있습니다...
              </p>
            </div>
          )}

          {!data.loading && data.price && data.price.output && (
            <div className="mb-6 p-4 bg-gray-900 border border-gray-800 rounded-lg">
              <h3 className="text-lg font-semibold mb-4 text-white">
                가격 정보{" "}
                {data.isRealtime && (
                  <span className="text-sm text-green-400">(실시간)</span>
                )}
              </h3>
              <div className="grid grid-cols-2 gap-4 mb-4">
                <div>
                  <p className="text-sm text-gray-400 mb-1">현재가</p>
                  <p className="text-2xl font-bold text-blue-400">
                    {parseFloat(
                      data.price.output.stck_prpr || 0
                    ).toLocaleString()}
                    원
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-400 mb-1">전일대비</p>
                  <p
                    className={`text-xl font-semibold ${
                      parseFloat(data.price.output.prdy_vrss || 0) >= 0
                        ? "text-red-400"
                        : "text-blue-400"
                    }`}
                  >
                    {parseFloat(data.price.output.prdy_vrss || 0) >= 0
                      ? "+"
                      : ""}
                    {parseFloat(
                      data.price.output.prdy_vrss || 0
                    ).toLocaleString()}
                    원
                  </p>
                  <p
                    className={`text-sm ${
                      parseFloat(data.price.output.prdy_ctrt || 0) >= 0
                        ? "text-red-400"
                        : "text-blue-400"
                    }`}
                  >
                    {parseFloat(data.price.output.prdy_ctrt || 0) >= 0
                      ? "+"
                      : ""}
                    {parseFloat(data.price.output.prdy_ctrt || 0).toFixed(2)}%
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-400 mb-1">거래량</p>
                  <p className="text-lg font-semibold text-white">
                    {parseInt(data.price.output.acml_vol || 0).toLocaleString()}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-gray-400 mb-1">업데이트 일시</p>
                  <p className="text-sm text-gray-300">
                    {data.lastUpdateTime
                      ? new Date(data.lastUpdateTime).toLocaleString("ko-KR", {
                          year: "numeric",
                          month: "2-digit",
                          day: "2-digit",
                          hour: "2-digit",
                          minute: "2-digit",
                          second: "2-digit",
                        })
                      : "-"}
                  </p>
                </div>
              </div>
            </div>
          )}

          {!data.loading && data.snapshot && data.candles.length > 0 && (
            <div className="space-y-6 flex-1 flex flex-col">
              <div className="bg-black border border-gray-800 rounded p-3 text-sm text-blue-300 mb-4 shrink-0">
                <div className="flex items-center justify-between mb-3">
                  <div className="text-white">
                    표시 중인 캔들: <strong>{data.candles.length}개</strong>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs text-gray-400 mb-3">
                  <div>
                    지지선:{" "}
                    <strong className="text-green-400">
                      {(data.snapshot.support || []).length}개
                    </strong>
                  </div>
                  <div>
                    저항선:{" "}
                    <strong className="text-red-400">
                      {(data.snapshot.resistance || []).length}개
                    </strong>
                  </div>
                  <div>
                    Order Block:{" "}
                    <strong className="text-green-400">
                      {
                        (data.snapshot.order_blocks || []).filter(
                          (ob) => ob.type === "BULLISH"
                        ).length
                      }
                    </strong>{" "}
                    /{" "}
                    <strong className="text-red-400">
                      {
                        (data.snapshot.order_blocks || []).filter(
                          (ob) => ob.type === "BEARISH"
                        ).length
                      }
                    </strong>
                  </div>
                  <div>
                    FVG:{" "}
                    <strong className="text-purple-400">
                      {(data.snapshot.fvg_zones || []).length}개
                    </strong>
                  </div>
                </div>
              </div>

              <div className="shrink-0">
                <CandleChart
                  candles={data.candles}
                  timeframe={timeframe}
                  orderBlocks={
                    showOrderBlocks ? data.snapshot.order_blocks || [] : []
                  }
                  fvgZones={showFVG ? data.snapshot.fvg_zones || [] : []}
                  support={showSupport ? data.snapshot.support || [] : []}
                  resistance={
                    showResistance ? data.snapshot.resistance || [] : []
                  }
                  swingPoints={data.snapshot.swing_points || []}
                  height={600}
                />
              </div>

              <div>
                {data.dailyAnalysis && data.snapshot && (
                  <DailyAnalysisReport
                    analysis={data.dailyAnalysis.analysis}
                    snapshot={data.snapshot}
                    symbol={symbol}
                  />
                )}

                <MarketSnapshot snapshot={data.snapshot} loading={false} />
              </div>
            </div>
          )}

          {!data.loading && !data.price && !data.error && (
            <div className="text-center py-8">
              <p className="text-gray-400">데이터를 조회해주세요.</p>
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="text-white">
      {/* 헤더 영역 */}
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold text-white">KODEX200 분석</h1>
        <div className="flex items-center gap-4">
          {/* WebSocket 연결 상태 표시 */}
          <div className="flex items-center gap-2">
            <div
              className={`w-2 h-2 rounded-full ${
                wsConnectionStatus === "connected"
                  ? "bg-green-500"
                  : wsConnectionStatus === "reconnecting"
                  ? "bg-yellow-500 animate-pulse"
                  : "bg-red-500"
              }`}
            />
            <span className="text-sm text-gray-400">
              {wsConnectionStatus === "connected"
                ? "실시간 연결됨"
                : wsConnectionStatus === "reconnecting"
                ? "재연결 중..."
                : "연결 끊김"}
            </span>
          </div>

          <button
            onClick={() => handleSearch()}
            disabled={kodex200Data.loading || inverseData.loading}
            className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:bg-gray-800 disabled:cursor-not-allowed text-sm"
          >
            {kodex200Data.loading || inverseData.loading
              ? "조회 중..."
              : "전체 조회"}
          </button>
          <button
            onClick={() => setIsSettingsModalOpen(true)}
            className="px-4 py-2 bg-gray-700 text-white rounded-md hover:bg-gray-600 flex items-center gap-2"
            title="설정"
          >
            <svg
              className="w-5 h-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
              />
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
              />
            </svg>
            설정
          </button>
        </div>
      </div>

      {/* 종합 분석 섹션 (Expandable) */}
      <div className="bg-black border border-gray-800 rounded-lg shadow mb-6">
        <button
          onClick={() => setIsComprehensiveExpanded(!isComprehensiveExpanded)}
          className="w-full flex items-center justify-between p-6 text-left hover:bg-gray-900 transition-colors"
        >
          <div>
            <h2 className="text-xl font-semibold text-white">종합 분석</h2>
            <p className="text-sm text-gray-400 mt-1">
              KODEX 200과 KODEX 200 인버스를 비교하여 종합 거래 전략을
              제시합니다.
            </p>
          </div>
          <div className="flex items-center gap-4">
            <button
              onClick={(e) => {
                e.stopPropagation();
                handleGenerateComprehensive();
              }}
              disabled={comprehensiveLoading}
              className="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:bg-gray-800 disabled:cursor-not-allowed"
            >
              {comprehensiveLoading ? "분석 중..." : "수동 생성하기"}
            </button>
            <svg
              className={`w-6 h-6 text-gray-400 transition-transform ${
                isComprehensiveExpanded ? "transform rotate-180" : ""
              }`}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M19 9l-7 7-7-7"
              />
            </svg>
          </div>
        </button>

        {isComprehensiveExpanded && (
          <div className="px-6 pb-6 border-t border-gray-800">
            {comprehensiveLoading && (
              <div className="text-center py-8">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
                <p className="mt-4 text-gray-300">
                  종합 분석을 생성하고 있습니다...
                </p>
              </div>
            )}

            {comprehensiveData && (
              <ComprehensiveAnalysis comprehensiveData={comprehensiveData} />
            )}

            {!comprehensiveData && !comprehensiveLoading && (
              <div className="text-center py-8">
                <p className="text-gray-400">
                  "수동 생성하기" 버튼을 클릭하여 종합 분석을 생성하세요.
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* 설정 모달 */}
      {isSettingsModalOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
          onClick={() => setIsSettingsModalOpen(false)}
        >
          <div
            className="bg-black border border-gray-800 rounded-lg shadow-lg p-6 w-full max-w-md"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-xl font-semibold text-white">설정</h2>
              <button
                onClick={() => setIsSettingsModalOpen(false)}
                className="text-gray-400 hover:text-white"
              >
                <svg
                  className="w-6 h-6"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
            </div>

            <div className="space-y-6">
              {/* 타임프레임 설정 */}
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  타임프레임
                </label>
                <select
                  value={timeframe}
                  onChange={(e) => setTimeframe(e.target.value)}
                  className="w-full px-3 py-2 border border-gray-700 rounded-md bg-black text-white"
                >
                  {timeframes.map((tf) => (
                    <option key={tf.value} value={tf.value}>
                      {tf.label}
                    </option>
                  ))}
                </select>
              </div>

              {/* 조회 방식 */}
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  조회 방식
                </label>
                <div className="flex gap-4">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="radio"
                      name="queryMode"
                      value="limit"
                      checked={queryMode === "limit"}
                      onChange={(e) => setQueryMode(e.target.value)}
                      className="w-4 h-4"
                    />
                    <span className="text-sm text-gray-300">일수/개수</span>
                  </label>
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="radio"
                      name="queryMode"
                      value="dateRange"
                      checked={queryMode === "dateRange"}
                      onChange={(e) => setQueryMode(e.target.value)}
                      className="w-4 h-4"
                    />
                    <span className="text-sm text-gray-300">날짜 범위</span>
                  </label>
                </div>
              </div>

              {/* 조회 옵션 */}
              {queryMode === "limit" ? (
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    표시할 개수
                  </label>
                  <input
                    type="number"
                    value={limit}
                    onChange={(e) => {
                      const newLimit = parseInt(e.target.value) || 240;
                      setLimit(newLimit);
                    }}
                    min="1"
                    max="10000"
                    className="w-full px-3 py-2 border border-gray-700 rounded-md bg-black text-white placeholder-gray-500"
                    placeholder="240"
                  />
                </div>
              ) : (
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-300 mb-2">
                      시작일
                    </label>
                    <input
                      type="date"
                      value={startDate}
                      onChange={(e) => setStartDate(e.target.value)}
                      className="w-full px-3 py-2 border border-gray-700 rounded-md bg-black text-white"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-300 mb-2">
                      종료일
                    </label>
                    <input
                      type="date"
                      value={endDate}
                      onChange={(e) => setEndDate(e.target.value)}
                      className="w-full px-3 py-2 border border-gray-700 rounded-md bg-black text-white"
                    />
                  </div>
                </div>
              )}

              {/* 모달 하단 버튼 */}
              <div className="flex gap-3 pt-4 border-t border-gray-800">
                <button
                  onClick={() => {
                    setIsSettingsModalOpen(false);
                    handleSearch();
                  }}
                  className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                >
                  적용 및 조회
                </button>
                <button
                  onClick={() => setIsSettingsModalOpen(false)}
                  className="px-4 py-2 bg-gray-700 text-white rounded-md hover:bg-gray-600"
                >
                  취소
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 두 ETF 좌우 배치 */}
      <div className="flex flex-col lg:flex-row gap-6 items-stretch">
        {renderETFSection(kodex200Data, ETFSymbols.KODEX_200, "KODEX 200")}
        {renderETFSection(
          inverseData,
          ETFSymbols.KODEX_INVERSE,
          "KODEX 200 인버스"
        )}
      </div>
    </div>
  );
};

export default Market;
