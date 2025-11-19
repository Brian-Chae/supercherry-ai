import { useEffect, useState } from "react";
import CandleChart from "../components/CandleChart";
import LLMDecision from "../components/LLMDecision";
import MarketSnapshot from "../components/MarketSnapshot";
import { DEFAULT_LIMIT, ETFSymbols, Timeframes } from "../constants";
import { llmService } from "../services/llm";
import { marketService } from "../services/market";
import { handleApiError, logError } from "../utils/errorHandler";

const MarketAnalysis = () => {
  const [symbol, setSymbol] = useState(ETFSymbols.KODEX_200);
  const [timeframe, setTimeframe] = useState(Timeframes.FIVE_MIN);
  const [limit, setLimit] = useState(DEFAULT_LIMIT);
  const [snapshot, setSnapshot] = useState(null);
  const [decision, setDecision] = useState(null);
  const [candles, setCandles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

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

  const handleAnalyze = async () => {
    if (!symbol.trim()) {
      setError("종목 코드를 입력해주세요.");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // 병렬로 데이터 조회
      const [snapshotData, candlesData, decisionData] = await Promise.all([
        marketService.getSnapshot(symbol, timeframe, limit),
        marketService.getCandles(symbol, timeframe, {
          limit: limit,
          order: "asc",
        }), // 사용자가 지정한 개수만큼 조회
        llmService.makeDecision({ symbol, timeframe, limit }),
      ]);

      setSnapshot(snapshotData);
      // 캔들 데이터를 시간순으로 정렬 (혹시 모를 정렬 문제 대비)
      const sortedCandles = (candlesData.candles || []).sort((a, b) => {
        return new Date(a.timestamp) - new Date(b.timestamp);
      });
      setCandles(sortedCandles);
      // decisionData는 이미 LLMDecisionResponse 형식이므로 그대로 사용
      setDecision(decisionData);
    } catch (err) {
      logError(err, "MarketAnalysis.handleAnalyze");
      setError(handleApiError(err));
    } finally {
      setLoading(false);
    }
  };

  // 컴포넌트 마운트 시 자동 분석
  useEffect(() => {
    if (symbol) {
      handleAnalyze();
    }
  }, []); // 초기 로드만

  return (
    <div className="text-white">
      <h1 className="text-2xl font-bold mb-6 text-white">시장 분석</h1>

      {/* 검색 폼 */}
      <div className="bg-black border border-gray-800 rounded-lg shadow p-6 mb-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">
              종목 코드
            </label>
            <input
              type="text"
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              placeholder={`예: ${ETFSymbols.KODEX_200}`}
              className="w-full px-3 py-2 border border-gray-700 rounded-md bg-black text-white placeholder-gray-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">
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
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">
              표시할 개수
            </label>
            <input
              type="number"
              value={limit}
              onChange={(e) => setLimit(parseInt(e.target.value) || 60)}
              placeholder="60"
              min="1"
              max="500"
              className="w-full px-3 py-2 border border-gray-700 rounded-md bg-black text-white placeholder-gray-500"
            />
          </div>
          <div className="flex items-end">
            <button
              onClick={handleAnalyze}
              disabled={loading}
              className="w-full px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:bg-gray-800 disabled:cursor-not-allowed"
            >
              {loading ? "분석 중..." : "분석 시작"}
            </button>
          </div>
        </div>

        {error && (
          <div className="mt-4 p-3 bg-red-900 border border-red-700 rounded text-red-200 text-sm">
            {error}
          </div>
        )}
      </div>

      {/* 결과 표시 */}
      {loading && (
        <div className="bg-black border border-gray-800 rounded-lg shadow p-6 mb-6">
          <div className="text-center py-8">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
            <p className="mt-4 text-gray-300">
              시장 데이터를 분석하고 있습니다...
            </p>
          </div>
        </div>
      )}

      {!loading && snapshot && (
        <div className="space-y-6">
          {/* 캔들 개수 및 분석 정보 표시 */}
          {candles.length > 0 && snapshot && (
            <div className="bg-black border border-gray-800 rounded p-3 text-sm text-blue-300 mb-4">
              <div className="flex items-center justify-between mb-3">
                <div className="text-white">
                  표시 중인 캔들: <strong>{candles.length}개</strong>
                </div>
              </div>

              {/* 통계 정보 */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs text-gray-400 mb-3">
                <div>
                  지지선:{" "}
                  <strong className="text-green-400">
                    {(snapshot.support || []).length}개
                  </strong>
                </div>
                <div>
                  저항선:{" "}
                  <strong className="text-red-400">
                    {(snapshot.resistance || []).length}개
                  </strong>
                </div>
                <div>
                  Order Block:{" "}
                  <strong className="text-green-400">
                    {
                      (snapshot.order_blocks || []).filter(
                        (ob) => ob.type === "BULLISH"
                      ).length
                    }
                  </strong>{" "}
                  /{" "}
                  <strong className="text-red-400">
                    {
                      (snapshot.order_blocks || []).filter(
                        (ob) => ob.type === "BEARISH"
                      ).length
                    }
                  </strong>
                </div>
                <div>
                  FVG:{" "}
                  <strong className="text-purple-400">
                    {(snapshot.fvg_zones || []).length}개
                  </strong>
                  {(snapshot.fvg_zones || []).filter((fvg) => !fvg.filled)
                    .length > 0 && (
                    <span className="text-purple-300">
                      {" "}
                      (미채움:{" "}
                      {
                        (snapshot.fvg_zones || []).filter((fvg) => !fvg.filled)
                          .length
                      }
                      개)
                    </span>
                  )}
                </div>
              </div>

              {/* 표시 옵션 토글 */}
              <div className="border-t border-gray-800 pt-3 mt-3">
                <div className="text-xs font-semibold text-blue-300 mb-2">
                  차트 표시 옵션
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {/* 지지선 토글 */}
                  <label className="flex items-center justify-between cursor-pointer">
                    <span className="text-xs text-gray-300">지지선</span>
                    <button
                      type="button"
                      onClick={() => setShowSupport(!showSupport)}
                      className={`relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${
                        showSupport ? "bg-green-500" : "bg-gray-700"
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          showSupport ? "translate-x-5" : "translate-x-1"
                        }`}
                      />
                    </button>
                  </label>

                  {/* 저항선 토글 */}
                  <label className="flex items-center justify-between cursor-pointer">
                    <span className="text-xs text-gray-300">저항선</span>
                    <button
                      type="button"
                      onClick={() => setShowResistance(!showResistance)}
                      className={`relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${
                        showResistance ? "bg-red-500" : "bg-gray-700"
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          showResistance ? "translate-x-5" : "translate-x-1"
                        }`}
                      />
                    </button>
                  </label>

                  {/* Order Block 토글 */}
                  <label className="flex items-center justify-between cursor-pointer">
                    <span className="text-xs text-gray-300">Order Block</span>
                    <button
                      type="button"
                      onClick={() => setShowOrderBlocks(!showOrderBlocks)}
                      className={`relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${
                        showOrderBlocks ? "bg-blue-500" : "bg-gray-700"
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          showOrderBlocks ? "translate-x-5" : "translate-x-1"
                        }`}
                      />
                    </button>
                  </label>

                  {/* FVG 토글 */}
                  <label className="flex items-center justify-between cursor-pointer">
                    <span className="text-xs text-gray-300">FVG</span>
                    <button
                      type="button"
                      onClick={() => setShowFVG(!showFVG)}
                      className={`relative inline-flex h-5 w-9 items-center rounded-full transition-colors ${
                        showFVG ? "bg-purple-500" : "bg-gray-700"
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          showFVG ? "translate-x-5" : "translate-x-1"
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
              candles={candles}
              timeframe={timeframe}
              orderBlocks={showOrderBlocks ? snapshot.order_blocks || [] : []}
              fvgZones={showFVG ? snapshot.fvg_zones || [] : []}
              support={showSupport ? snapshot.support || [] : []}
              resistance={showResistance ? snapshot.resistance || [] : []}
              swingPoints={snapshot.swing_points || []}
              height={1200}
            />
          )}

          {/* Market Snapshot */}
          <MarketSnapshot snapshot={snapshot} loading={false} />

          {/* LLM Decision */}
          {decision && <LLMDecision decision={decision} loading={false} />}
        </div>
      )}

      {!loading && !snapshot && !error && (
        <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
          <p className="text-gray-400 text-center py-8">
            종목 코드를 입력하고 분석을 시작해주세요.
          </p>
        </div>
      )}
    </div>
  );
};

export default MarketAnalysis;
