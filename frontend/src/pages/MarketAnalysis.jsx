import { useState, useEffect } from 'react';
import { marketService } from '../services/market';
import { llmService } from '../services/llm';
import MarketSnapshot from '../components/MarketSnapshot';
import LLMDecision from '../components/LLMDecision';
import CandleChart from '../components/CandleChart';

const MarketAnalysis = () => {
  const [symbol, setSymbol] = useState('069500'); // 기본값: KODEX200
  const [timeframe, setTimeframe] = useState('5m');
  const [snapshot, setSnapshot] = useState(null);
  const [decision, setDecision] = useState(null);
  const [candles, setCandles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const timeframes = [
    { value: '1m', label: '1분' },
    { value: '5m', label: '5분' },
    { value: '15m', label: '15분' },
    { value: '1h', label: '1시간' },
    { value: '4h', label: '4시간' },
    { value: '1d', label: '일봉' },
    { value: '1w', label: '주봉' },
  ];

  const handleAnalyze = async () => {
    if (!symbol.trim()) {
      setError('종목 코드를 입력해주세요.');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      // 병렬로 데이터 조회
      const [snapshotData, candlesData, decisionData] = await Promise.all([
        marketService.getSnapshot(symbol, timeframe, 200),
        marketService.getCandles(symbol, timeframe, { limit: 240, order: 'asc' }), // 시간순 정렬 (2배 증가: 120 -> 240)
        llmService.makeDecision({ symbol, timeframe, limit: 200 }),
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
      console.error('Analysis failed:', err);
      setError(err.response?.data?.detail || err.message || '분석 실패');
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
    <div>
      <h1 className="text-2xl font-bold mb-6">시장 분석</h1>

      {/* 검색 폼 */}
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              종목 코드
            </label>
            <input
              type="text"
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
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
          <div className="flex items-end">
            <button
              onClick={handleAnalyze}
              disabled={loading}
              className="w-full px-6 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {loading ? '분석 중...' : '분석 시작'}
            </button>
          </div>
        </div>

        {error && (
          <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded text-red-700 text-sm">
            {error}
          </div>
        )}
      </div>

      {/* 결과 표시 */}
      {loading && (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="text-center py-8">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
            <p className="mt-4 text-gray-600">시장 데이터를 분석하고 있습니다...</p>
          </div>
        </div>
      )}

      {!loading && snapshot && (
        <div className="space-y-6">
          {/* 캔들 차트 */}
          {candles.length > 0 && (
            <CandleChart 
              candles={candles} 
              timeframe={timeframe}
              orderBlocks={snapshot.order_blocks || []}
              fvgZones={snapshot.fvg_zones || []}
              support={snapshot.support || []}
              resistance={snapshot.resistance || []}
              swingPoints={snapshot.swing_points || []}
              height={1200}
            />
          )}

          {/* Market Snapshot */}
          <MarketSnapshot snapshot={snapshot} loading={false} />

          {/* LLM Decision */}
          {decision && (
            <LLMDecision decision={decision} loading={false} />
          )}
        </div>
      )}

      {!loading && !snapshot && !error && (
        <div className="bg-white rounded-lg shadow p-6">
          <p className="text-gray-500 text-center py-8">
            종목 코드를 입력하고 분석을 시작해주세요.
          </p>
        </div>
      )}
    </div>
  );
};

export default MarketAnalysis;

