/**
 * Market Snapshot 컴포넌트
 * 시장 스냅샷 데이터를 시각적으로 표시합니다.
 */
const MarketSnapshot = ({ snapshot, loading }) => {
  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <div className="animate-pulse">
          <div className="h-4 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="space-y-2">
            <div className="h-4 bg-gray-200 rounded"></div>
            <div className="h-4 bg-gray-200 rounded w-5/6"></div>
          </div>
        </div>
      </div>
    );
  }

  if (!snapshot) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <p className="text-gray-500">시장 스냅샷 데이터가 없습니다.</p>
      </div>
    );
  }

  const getTrendColor = (trend) => {
    switch (trend?.toUpperCase()) {
      case 'UPTREND':
        return 'text-green-600';
      case 'DOWNTREND':
        return 'text-red-600';
      case 'SIDEWAYS':
        return 'text-gray-600';
      default:
        return 'text-gray-600';
    }
  };

  const getRSIStatus = (rsi) => {
    if (!rsi) return { label: 'N/A', color: 'text-gray-500' };
    if (rsi > 70) return { label: '과매수', color: 'text-red-600' };
    if (rsi < 30) return { label: '과매도', color: 'text-green-600' };
    return { label: '정상', color: 'text-gray-600' };
  };

  const rsiStatus = getRSIStatus(snapshot.rsi);
  const marketStructure = snapshot.market_structure || {};

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-xl font-semibold mb-4">시장 스냅샷</h2>
      
      {/* 기본 정보 */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <div>
          <div className="text-sm text-gray-500 mb-1">종목</div>
          <div className="text-lg font-semibold">{snapshot.symbol}</div>
        </div>
        <div>
          <div className="text-sm text-gray-500 mb-1">타임프레임</div>
          <div className="text-lg font-semibold">{snapshot.timeframe}</div>
        </div>
        <div>
          <div className="text-sm text-gray-500 mb-1">현재가</div>
          <div className="text-lg font-semibold">{snapshot.price?.toLocaleString()}원</div>
        </div>
        <div>
          <div className="text-sm text-gray-500 mb-1">트렌드</div>
          <div className={`text-lg font-semibold ${getTrendColor(snapshot.trend)}`}>
            {snapshot.trend || 'N/A'}
          </div>
        </div>
      </div>

      {/* 기술 지표 */}
      <div className="border-t pt-4 mb-6">
        <h3 className="text-md font-semibold mb-3">기술 지표</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-gray-50 p-3 rounded">
            <div className="text-sm text-gray-500 mb-1">RSI</div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-semibold">{snapshot.rsi?.toFixed(2) || 'N/A'}</span>
              <span className={`text-sm ${rsiStatus.color}`}>({rsiStatus.label})</span>
            </div>
          </div>
          <div className="bg-gray-50 p-3 rounded">
            <div className="text-sm text-gray-500 mb-1">EMA(20)</div>
            <div className="text-lg font-semibold">
              {snapshot.ema ? `${snapshot.ema.toFixed(2)}원` : 'N/A'}
            </div>
          </div>
          <div className="bg-gray-50 p-3 rounded">
            <div className="text-sm text-gray-500 mb-1">ATR(14)</div>
            <div className="text-lg font-semibold">
              {snapshot.atr ? `${snapshot.atr.toFixed(2)}원` : 'N/A'}
            </div>
          </div>
        </div>
      </div>

      {/* 시장 구조 */}
      <div className="border-t pt-4 mb-6">
        <h3 className="text-md font-semibold mb-3">시장 구조</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="bg-green-50 p-2 rounded text-center">
            <div className="text-xs text-gray-500 mb-1">Higher Highs</div>
            <div className="text-lg font-semibold text-green-600">
              {marketStructure.higher_highs || 0}
            </div>
          </div>
          <div className="bg-green-50 p-2 rounded text-center">
            <div className="text-xs text-gray-500 mb-1">Higher Lows</div>
            <div className="text-lg font-semibold text-green-600">
              {marketStructure.higher_lows || 0}
            </div>
          </div>
          <div className="bg-red-50 p-2 rounded text-center">
            <div className="text-xs text-gray-500 mb-1">Lower Highs</div>
            <div className="text-lg font-semibold text-red-600">
              {marketStructure.lower_highs || 0}
            </div>
          </div>
          <div className="bg-red-50 p-2 rounded text-center">
            <div className="text-xs text-gray-500 mb-1">Lower Lows</div>
            <div className="text-lg font-semibold text-red-600">
              {marketStructure.lower_lows || 0}
            </div>
          </div>
        </div>
      </div>

      {/* 지지/저항선 */}
      {(snapshot.support?.length > 0 || snapshot.resistance?.length > 0) && (
        <div className="border-t pt-4 mb-6">
          <h3 className="text-md font-semibold mb-3">지지/저항선</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {snapshot.support?.length > 0 && (
              <div>
                <div className="text-sm text-gray-500 mb-2">지지선</div>
                <div className="flex flex-wrap gap-2">
                  {snapshot.support.map((price, idx) => (
                    <span key={idx} className="bg-green-100 text-green-800 px-3 py-1 rounded text-sm">
                      {price.toLocaleString()}원
                    </span>
                  ))}
                </div>
              </div>
            )}
            {snapshot.resistance?.length > 0 && (
              <div>
                <div className="text-sm text-gray-500 mb-2">저항선</div>
                <div className="flex flex-wrap gap-2">
                  {snapshot.resistance.map((price, idx) => (
                    <span key={idx} className="bg-red-100 text-red-800 px-3 py-1 rounded text-sm">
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
        <div className="border-t pt-4">
          <h3 className="text-md font-semibold mb-3">고급 패턴</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <div className="text-sm text-gray-500 mb-2">Order Blocks</div>
              <div className="text-lg font-semibold">{snapshot.order_blocks?.length || 0}개</div>
            </div>
            <div>
              <div className="text-sm text-gray-500 mb-2">Fair Value Gaps</div>
              <div className="text-lg font-semibold">{snapshot.fvg_zones?.length || 0}개</div>
            </div>
          </div>
        </div>
      )}

      {/* 요약 */}
      {snapshot.notes && (
        <div className="border-t pt-4 mt-6">
          <h3 className="text-md font-semibold mb-2">요약</h3>
          <p className="text-sm text-gray-700 whitespace-pre-wrap">{snapshot.notes}</p>
        </div>
      )}
    </div>
  );
};

export default MarketSnapshot;

