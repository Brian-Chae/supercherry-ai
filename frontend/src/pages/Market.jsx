import { useState, useEffect, useRef } from 'react';
import { marketService } from '../services/market';
import { realtimeService } from '../services/realtime';
import MarketSnapshot from '../components/MarketSnapshot';
import CandleChart from '../components/CandleChart';

const Market = () => {
  const [symbol, setSymbol] = useState('069500'); // 기본값: KODEX200
  const [timeframe, setTimeframe] = useState('1d'); // 기본값: 일봉
  const [price, setPrice] = useState(null);
  const [snapshot, setSnapshot] = useState(null);
  const [candles, setCandles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [isRealtime, setIsRealtime] = useState(false);
  const [error, setError] = useState(null);
  const priceUpdateRef = useRef(null);
  const candlesRef = useRef([]);
  const isRealtimeRef = useRef(false);

  // 캔들 조회 옵션
  const [queryMode, setQueryMode] = useState('limit'); // 'limit' 또는 'dateRange'
  const [limit, setLimit] = useState(240); // 일수/개수
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const timeframes = [
    { value: '1m', label: '1분' },
    { value: '5m', label: '5분' },
    { value: '15m', label: '15분' },
    { value: '1h', label: '1시간' },
    { value: '4h', label: '4시간' },
    { value: '1d', label: '일봉' },
    { value: '1w', label: '주봉' },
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
                
                console.log('[Market] 실시간 캔들 업데이트:', {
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
    if (queryMode === 'dateRange') {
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
      
      if (queryMode === 'limit') {
        // limit 모드: 최신 N개를 가져온 후 시간순으로 정렬
        candleOptions.limit = limit;
        candleOptions.order = 'desc'; // 최신순으로 가져오기
      } else if (queryMode === 'dateRange') {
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
        console.log(`[Market] 조회된 캔들 개수: ${sortedCandles.length}`);
        console.log(`[Market] 첫 번째 캔들: ${new Date(first.timestamp).toLocaleString('ko-KR')} - 종가: ${first.close}`);
        console.log(`[Market] 마지막 캔들: ${new Date(last.timestamp).toLocaleString('ko-KR')} - 종가: ${last.close}`);
        console.log(`[Market] 조회 옵션:`, candleOptions);
      }
      
      setCandles(sortedCandles);
      candlesRef.current = sortedCandles; // ref도 업데이트
    } catch (err) {
      console.error('Failed to fetch market data:', err);
      setError(err.response?.data?.detail || err.message || '데이터 조회 실패');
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

  // 컴포넌트 마운트 시 초기 데이터 로드
  useEffect(() => {
    if (symbol) {
      handleSearch();
    }
  }, []); // 초기 로드만

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">현재가</h1>
      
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
              <div className="flex items-center justify-between mb-2">
                <div>
                  표시 중인 캔들: <strong>{candles.length}개</strong>
                  {queryMode === 'limit' && ` (최신 ${limit}개 조회)`}
                  {queryMode === 'dateRange' && ` (${startDate} ~ ${endDate})`}
                </div>
              </div>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-xs text-gray-600">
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
            </div>
          )}
          
          {/* 캔들 차트 */}
          {candles.length > 0 && (
            <CandleChart 
              key={`chart-${candles.length}-${timeframe}-${limit}-${startDate}-${endDate}`}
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
        </div>
      )}

      {!loading && !price && !error && (
        <div className="bg-white rounded-lg shadow p-6">
          <p className="text-gray-500 text-center py-8">
            종목 코드를 입력하고 조회해주세요.
          </p>
        </div>
      )}
    </div>
  );
};

export default Market;

