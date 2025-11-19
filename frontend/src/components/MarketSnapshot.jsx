/**
 * Market Snapshot 컴포넌트
 * 시장 스냅샷 데이터를 시각적으로 표시합니다.
 */
const MarketSnapshot = ({ snapshot, loading }) => {
  if (loading) {
    return (
      <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
        <div className="animate-pulse">
          <div className="h-4 bg-gray-800 rounded w-1/4 mb-4"></div>
          <div className="space-y-2">
            <div className="h-4 bg-gray-800 rounded"></div>
            <div className="h-4 bg-gray-800 rounded w-5/6"></div>
          </div>
        </div>
      </div>
    );
  }

  if (!snapshot) {
    return (
      <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
        <p className="text-gray-400">시장 스냅샷 데이터가 없습니다.</p>
      </div>
    );
  }

  const getTrendColor = (trend) => {
    switch (trend?.toUpperCase()) {
      case 'UPTREND':
        return 'text-green-400';
      case 'DOWNTREND':
        return 'text-red-400';
      case 'SIDEWAYS':
        return 'text-gray-400';
      default:
        return 'text-gray-400';
    }
  };

  const getRSIStatus = (rsi) => {
    if (!rsi) return { label: 'N/A', color: 'text-gray-400' };
    if (rsi > 70) return { label: '과매수', color: 'text-red-400' };
    if (rsi < 30) return { label: '과매도', color: 'text-green-400' };
    return { label: '정상', color: 'text-gray-400' };
  };

  const rsiStatus = getRSIStatus(snapshot.rsi);
  const marketStructure = snapshot.market_structure || {};

  return (
    <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
      <h2 className="text-xl font-semibold mb-4 text-white">시장 스냅샷</h2>
      
      {/* 기본 정보 */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <div>
          <div className="text-sm text-gray-400 mb-1">종목</div>
          <div className="text-lg font-semibold text-white">{snapshot.symbol}</div>
        </div>
        <div>
          <div className="text-sm text-gray-400 mb-1">타임프레임</div>
          <div className="text-lg font-semibold text-white">{snapshot.timeframe}</div>
        </div>
        <div>
          <div className="text-sm text-gray-400 mb-1">현재가</div>
          <div className="text-lg font-semibold text-white">{snapshot.price?.toLocaleString()}원</div>
        </div>
        <div>
          <div className="text-sm text-gray-400 mb-1">트렌드</div>
          <div className={`text-lg font-semibold ${getTrendColor(snapshot.trend)}`}>
            {snapshot.trend || 'N/A'}
          </div>
        </div>
      </div>

      {/* 기술 지표 */}
      <div className="border-t border-gray-800 pt-4 mb-6">
        <h3 className="text-md font-semibold mb-3 text-white">기술 지표</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-gray-900 border border-gray-800 p-3 rounded">
            <div className="text-sm text-gray-400 mb-1">RSI</div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-semibold text-white">{snapshot.rsi?.toFixed(2) || 'N/A'}</span>
              <span className={`text-sm ${rsiStatus.color}`}>({rsiStatus.label})</span>
            </div>
          </div>
          <div className="bg-gray-900 border border-gray-800 p-3 rounded">
            <div className="text-sm text-gray-400 mb-1">EMA(20)</div>
            <div className="text-lg font-semibold text-white">
              {snapshot.ema ? `${snapshot.ema.toFixed(2)}원` : 'N/A'}
            </div>
          </div>
          <div className="bg-gray-900 border border-gray-800 p-3 rounded">
            <div className="text-sm text-gray-400 mb-1">ATR(14)</div>
            <div className="text-lg font-semibold text-white">
              {snapshot.atr ? `${snapshot.atr.toFixed(2)}원` : 'N/A'}
            </div>
          </div>
        </div>
      </div>

      {/* 시장 구조 */}
      <div className="border-t border-gray-800 pt-4 mb-6">
        <h3 className="text-md font-semibold mb-3 text-white">시장 구조</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="bg-green-900 border border-green-700 p-2 rounded text-center">
            <div className="text-xs text-gray-400 mb-1">Higher Highs</div>
            <div className="text-lg font-semibold text-green-400">
              {marketStructure.higher_highs || 0}
            </div>
          </div>
          <div className="bg-green-900 border border-green-700 p-2 rounded text-center">
            <div className="text-xs text-gray-400 mb-1">Higher Lows</div>
            <div className="text-lg font-semibold text-green-400">
              {marketStructure.higher_lows || 0}
            </div>
          </div>
          <div className="bg-red-900 border border-red-700 p-2 rounded text-center">
            <div className="text-xs text-gray-400 mb-1">Lower Highs</div>
            <div className="text-lg font-semibold text-red-400">
              {marketStructure.lower_highs || 0}
            </div>
          </div>
          <div className="bg-red-900 border border-red-700 p-2 rounded text-center">
            <div className="text-xs text-gray-400 mb-1">Lower Lows</div>
            <div className="text-lg font-semibold text-red-400">
              {marketStructure.lower_lows || 0}
            </div>
          </div>
        </div>
      </div>

      {/* 지지/저항선 */}
      {(snapshot.support?.length > 0 || snapshot.resistance?.length > 0) && (
        <div className="border-t border-gray-800 pt-4 mb-6">
          <h3 className="text-md font-semibold mb-3 text-white">지지/저항선</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {snapshot.support?.length > 0 && (
              <div>
                <div className="text-sm text-gray-400 mb-2">지지선</div>
                <div className="flex flex-wrap gap-2">
                  {snapshot.support.map((price, idx) => (
                    <span key={idx} className="bg-green-900 border border-green-700 text-green-300 px-3 py-1 rounded text-sm">
                      {price.toLocaleString()}원
                    </span>
                  ))}
                </div>
              </div>
            )}
            {snapshot.resistance?.length > 0 && (
              <div>
                <div className="text-sm text-gray-400 mb-2">저항선</div>
                <div className="flex flex-wrap gap-2">
                  {snapshot.resistance.map((price, idx) => (
                    <span key={idx} className="bg-red-900 border border-red-700 text-red-300 px-3 py-1 rounded text-sm">
                      {price.toLocaleString()}원
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Order Blocks & FVG */}
      {(snapshot.order_blocks?.length > 0 || snapshot.fvg_zones?.length > 0) && (
        <div className="border-t border-gray-800 pt-4">
          <h3 className="text-md font-semibold mb-3 text-white">고급 패턴</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <div className="text-sm text-gray-400 mb-2">Order Blocks</div>
              <div className="text-lg font-semibold text-white">{snapshot.order_blocks?.length || 0}개</div>
            </div>
            <div>
              <div className="text-sm text-gray-400 mb-2">Fair Value Gaps</div>
              <div className="text-lg font-semibold text-white">{snapshot.fvg_zones?.length || 0}개</div>
            </div>
          </div>
        </div>
      )}

      {/* 요약 */}
      {snapshot.notes && (
        <div className="border-t border-gray-800 pt-4 mt-6">
          <h3 className="text-md font-semibold mb-2 text-white">요약</h3>
          <p className="text-sm text-gray-300 whitespace-pre-wrap bg-gray-900 border border-gray-800 p-4 rounded">{snapshot.notes}</p>
        </div>
      )}
    </div>
  );
};

export default MarketSnapshot;

