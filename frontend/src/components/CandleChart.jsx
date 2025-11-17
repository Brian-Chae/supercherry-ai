/**
 * 캔들 차트 컴포넌트
 * OHLCV 데이터를 캔들스틱 차트로 표시합니다.
 * TradingView 스타일의 캔들스틱 차트 구현
 */
import { useMemo } from 'react';
import {
  ComposedChart,
  Bar,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceArea,
  ReferenceLine,
  Customized
} from 'recharts';

// 날짜 포맷 함수 (컴포넌트 외부로 이동하여 재생성 방지)
const formatDate = (date, tf) => {
  const d = new Date(date);
  switch (tf) {
    case '1m':
    case '5m':
    case '15m':
      return `${d.getMonth() + 1}/${d.getDate()} ${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`;
    case '1h':
    case '4h':
      return `${d.getMonth() + 1}/${d.getDate()} ${d.getHours()}시`;
    case '1d':
      return `${d.getMonth() + 1}/${d.getDate()}`;
    case '1w':
      return `${d.getMonth() + 1}/${d.getDate()}`;
    default:
      return d.toLocaleDateString();
  }
};

const CandleChart = ({ candles, timeframe, showVolume = true, showRSI = true, height = 800, orderBlocks = [], fvgZones = [], support = [], resistance = [], swingPoints = [] }) => {
  // 높이 분할: 캔들 차트 40%, 거래량 차트 20%, RSI 차트 40% (전체 높이를 2배로 증가)
  const candleHeight = showVolume || showRSI ? Math.floor(height * 0.4) : height;
  const volumeHeight = showVolume ? Math.floor(height * 0.2) : 0;
  const rsiHeight = showRSI ? Math.floor(height * 0.4) : 0;

  // RSI 계산 함수 (기간: 14)
  const calculateRSI = (prices, period = 14) => {
    if (prices.length < period + 1) return null;
    
    const changes = [];
    for (let i = 1; i < prices.length; i++) {
      changes.push(prices[i] - prices[i - 1]);
    }
    
    const rsiValues = [];
    let avgGain = 0;
    let avgLoss = 0;
    
    // 초기 평균 계산 (첫 period개)
    for (let i = 0; i < period; i++) {
      if (changes[i] > 0) {
        avgGain += changes[i];
      } else {
        avgLoss += Math.abs(changes[i]);
      }
    }
    avgGain /= period;
    avgLoss /= period;
    
    // 첫 RSI 값
    if (avgLoss === 0) {
      rsiValues.push(100);
    } else {
      const rs = avgGain / avgLoss;
      rsiValues.push(100 - (100 / (1 + rs)));
    }
    
    // 나머지 RSI 값 계산 (Wilder's smoothing)
    for (let i = period; i < changes.length; i++) {
      const gain = changes[i] > 0 ? changes[i] : 0;
      const loss = changes[i] < 0 ? Math.abs(changes[i]) : 0;
      
      avgGain = (avgGain * (period - 1) + gain) / period;
      avgLoss = (avgLoss * (period - 1) + loss) / period;
      
      if (avgLoss === 0) {
        rsiValues.push(100);
      } else {
        const rs = avgGain / avgLoss;
        rsiValues.push(100 - (100 / (1 + rs)));
      }
    }
    
    return rsiValues;
  };

  // RSI Signal 계산 함수 (RSI의 이동평균, 기간: 6)
  const calculateRSISignal = (rsiValues, signalPeriod = 6) => {
    if (!rsiValues || rsiValues.length < signalPeriod) return null;
    
    const signalValues = [];
    
    // 첫 signalPeriod개는 이동평균 계산 불가
    for (let i = 0; i < signalPeriod - 1; i++) {
      signalValues.push(null);
    }
    
    // 이동평균 계산
    for (let i = signalPeriod - 1; i < rsiValues.length; i++) {
      let sum = 0;
      for (let j = i - signalPeriod + 1; j <= i; j++) {
        sum += rsiValues[j];
      }
      signalValues.push(sum / signalPeriod);
    }
    
    return signalValues;
  };

  // 캔들 데이터를 차트 형식으로 변환
  const chartData = useMemo(() => {
    if (!candles || candles.length === 0) return [];

    const closes = candles.map(c => parseFloat(c.close));
    const rsiValues = calculateRSI(closes, 14); // RSI 기간: 14
    const rsiSignalValues = rsiValues ? calculateRSISignal(rsiValues, 6) : null; // Signal 기간: 6
    
    return candles.map((candle, index) => {
      const date = new Date(candle.timestamp);
      const dateStr = formatDate(date, timeframe);
      
      // RSI 값 (첫 14개는 null, rsiValues는 changes.length - 14 + 1개)
      // rsiValues[0]은 candles[14]에 해당
      const rsi = rsiValues && index >= 14 ? rsiValues[index - 14] : null;
      
      // RSI Signal 값 (RSI가 있어야 하고, signalPeriod(6)개 이상의 RSI 값이 있어야 함)
      // rsiSignalValues[0]은 rsiValues[5]에 해당하므로, candles[14+5] = candles[19]부터
      const rsiSignal = rsiSignalValues && rsi && index >= 19 ? rsiSignalValues[index - 19] : null;
      
      // 거래량 변화 계산 (이전 캔들과 비교)
      const currentVolume = parseFloat(candle.volume);
      const prevVolume = index > 0 ? parseFloat(candles[index - 1].volume) : currentVolume;
      const volumeChange = currentVolume - prevVolume;
      const isVolumeUp = volumeChange > 0; // 증가하면 true, 감소하면 false
      
      return {
        date: dateStr,
        timestamp: candle.timestamp,
        open: candle.open,
        high: candle.high,
        low: candle.low,
        close: candle.close,
        volume: candle.volume,
        rsi: rsi,
        rsiSignal: rsiSignal, // RSI Signal 추가
        // 캔들스틱을 위한 계산
        bodyTop: Math.max(candle.open, candle.close),
        bodyBottom: Math.min(candle.open, candle.close),
        bodyHeight: Math.abs(candle.close - candle.open),
        isUp: candle.close >= candle.open,
        // 거래량 변화 정보
        isVolumeUp: isVolumeUp,
        volumeChange: volumeChange,
      };
    });
  }, [candles, timeframe]);

  // 가격 범위 계산
  const priceRange = useMemo(() => {
    if (chartData.length === 0) return { min: 0, max: 100 };
    
    const prices = chartData.flatMap(d => [d.high, d.low]);
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const padding = (max - min) * 0.1;
    
    return {
      min: Math.max(0, min - padding),
      max: max + padding,
    };
  }, [chartData]);

  // Custom Tooltip
  const CustomTooltip = ({ active, payload, coordinate, label }) => {
    if (!active) return null;
    
    // label(날짜 문자열)을 사용하여 chartData에서 정확한 데이터 찾기
    let data = null;
    
    if (label) {
      // label은 X축의 날짜 값 (예: "11/17 11:26")
      data = chartData.find(d => d.date === label);
    }
    
    // label로 찾지 못하면 payload에서 찾기
    if (!data && payload && payload.length > 0 && payload[0].payload) {
      data = payload[0].payload;
    }
    
    // 여전히 찾지 못하면 coordinate를 사용하여 가장 가까운 데이터 찾기
    let dataIndex = -1;
    if (!data && coordinate && chartData.length > 0) {
      // 차트의 전체 너비를 가정하고 X 좌표를 사용하여 인덱스 계산
      // 이는 근사치이지만 작동할 수 있음
      // 실제 차트 너비를 정확히 알 수 없으므로, 데이터 개수로 나눔
      const chartWidth = 800; // 대략적인 차트 너비 (실제로는 ResponsiveContainer의 너비)
      const barWidth = chartWidth / chartData.length;
      dataIndex = Math.floor(coordinate.x / barWidth);
      dataIndex = Math.max(0, Math.min(dataIndex, chartData.length - 1));
      data = chartData[dataIndex];
    } else if (data) {
      // data를 찾았으면 인덱스도 찾기
      dataIndex = chartData.findIndex(d => d.timestamp === data.timestamp);
    }
    
    if (!data) return null;
    
    // 해당 인덱스의 Order Block과 FVG 찾기
    const relatedOB = orderBlockAreas?.find(ob => ob.index === dataIndex);
    const relatedFVG = fvgAreas?.find(fvg => fvg.index === dataIndex);
    
    return (
      <div className="bg-white p-3 border border-gray-300 rounded shadow-lg max-w-xs">
        <p className="font-semibold mb-2">{data.date}</p>
        <div className="space-y-1 text-sm">
          <div className="flex justify-between gap-4">
            <span className="text-gray-500">시가:</span>
            <span className="font-medium">{data.open?.toLocaleString()}원</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-500">고가:</span>
            <span className="font-medium text-red-600">{data.high?.toLocaleString()}원</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-500">저가:</span>
            <span className="font-medium text-blue-600">{data.low?.toLocaleString()}원</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-500">종가:</span>
            <span className={`font-medium ${data.isUp ? 'text-red-600' : 'text-blue-600'}`}>
              {data.close?.toLocaleString()}원
            </span>
          </div>
          {showVolume && (
            <div className="flex justify-between gap-4 border-t pt-1 mt-1">
              <span className="text-gray-500">거래량:</span>
              <span className="font-medium">{data.volume?.toLocaleString()}</span>
            </div>
          )}
          
          {/* Order Block 정보 */}
          {relatedOB && (
            <div className="border-t pt-2 mt-2">
              <p className="font-semibold text-xs mb-1 text-gray-700">
                Order Block ({relatedOB.type === 'BULLISH' ? '상승' : '하락'})
              </p>
              <div className="space-y-0.5 text-xs">
                <div className="flex justify-between gap-4">
                  <span className="text-gray-500">상단:</span>
                  <span className="font-medium">{Math.round(relatedOB.y2).toLocaleString()}원</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-gray-500">하단:</span>
                  <span className="font-medium">{Math.round(relatedOB.y1).toLocaleString()}원</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-gray-500">상태:</span>
                  <span className={`font-medium ${relatedOB.filled ? 'text-gray-500' : 'text-green-600'}`}>
                    {relatedOB.filled ? '채움됨' : '미채움'}
                  </span>
                </div>
              </div>
            </div>
          )}
          
          {/* FVG 정보 */}
          {relatedFVG && (
            <div className="border-t pt-2 mt-2">
              <p className="font-semibold text-xs mb-1 text-purple-700">
                FVG ({relatedFVG.type === 'BULLISH' ? '상승' : '하락'})
              </p>
              <div className="space-y-0.5 text-xs">
                <div className="flex justify-between gap-4">
                  <span className="text-gray-500">상단:</span>
                  <span className="font-medium">{Math.round(relatedFVG.y2).toLocaleString()}원</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-gray-500">하단:</span>
                  <span className="font-medium">{Math.round(relatedFVG.y1).toLocaleString()}원</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-gray-500">채움 비율:</span>
                  <span className={`font-medium ${
                    relatedFVG.fill_ratio === 0 ? 'text-purple-600' : 
                    relatedFVG.fill_ratio < 1 ? 'text-orange-600' : 
                    'text-gray-500'
                  }`}>
                    {Math.round((relatedFVG.fill_ratio || 0) * 100)}%
                  </span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-gray-500">상태:</span>
                  <span className={`font-medium ${
                    relatedFVG.filled || (relatedFVG.fill_ratio || 0) >= 1 ? 'text-gray-500' : 'text-purple-600'
                  }`}>
                    {relatedFVG.filled || (relatedFVG.fill_ratio || 0) >= 1 ? '완전 채움' : 
                     (relatedFVG.fill_ratio || 0) > 0 ? '부분 채움' : '미채움'}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  };

  // Custom Candle Shape - Bar 차트의 shape prop 사용
  // Recharts는 각 Bar에 대해 shape 함수를 호출하며, props에 좌표 정보를 제공합니다
  const renderCandleShape = (props) => {
    const { x, y, width, height, payload } = props;
    if (!payload) return null;
    
    const { high, low, open, close, isUp } = payload;
    const { min, max } = priceRange;
    
    // Recharts의 Y축 스케일을 사용하여 좌표 계산
    // y는 Bar의 하단 위치, height는 Bar의 높이
    // 실제 차트 영역의 높이를 계산해야 함
    const chartAreaHeight = candleHeight - 80; // margin 제외
    
    // Y 좌표 계산 함수 (SVG 좌표계: 위가 0)
    const getY = (value) => {
      const ratio = (value - min) / (max - min);
      const topMargin = 5;
      // y는 Bar의 하단이므로, 차트 상단에서부터의 거리를 계산
      return topMargin + (chartAreaHeight * (1 - ratio));
    };
    
    const centerX = x + width / 2;
    const candleWidth = Math.max(4, width * 0.7);
    const candleX = x + (width - candleWidth) / 2;
    
    // Y 위치 계산
    const highY = getY(high);
    const lowY = getY(low);
    const openY = getY(open);
    const closeY = getY(close);
    
    // 상승/하락 색상 (TradingView 스타일: 상승=빨강, 하락=파랑)
    const color = isUp ? '#ef4444' : '#3b82f6';
    const strokeColor = isUp ? '#dc2626' : '#2563eb';
    
    // 몸통의 상단과 하단
    const bodyTop = Math.min(openY, closeY);
    const bodyBottom = Math.max(openY, closeY);
    const bodyHeight = Math.max(2, bodyBottom - bodyTop);
    
    return (
      <g>
        {/* 위꼬리 (고가에서 몸통 상단까지) */}
        <line
          x1={centerX}
          y1={highY}
          x2={centerX}
          y2={bodyTop}
          stroke={color}
          strokeWidth={2}
        />
        
        {/* 아래꼬리 (몸통 하단에서 저가까지) */}
        <line
          x1={centerX}
          y1={bodyBottom}
          x2={centerX}
          y2={lowY}
          stroke={color}
          strokeWidth={2}
        />
        
        {/* 몸통 (시가-종가) */}
        <rect
          x={candleX}
          y={bodyTop}
          width={candleWidth}
          height={bodyHeight}
          fill={color}
          stroke={strokeColor}
          strokeWidth={1}
        />
      </g>
    );
  };

  if (!candles || candles.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <p className="text-gray-500 text-center py-8">캔들 데이터가 없습니다.</p>
      </div>
    );
  }

  // Order Block과 FVG를 차트 데이터와 매칭
  const orderBlockAreas = useMemo(() => {
    if (!orderBlocks || orderBlocks.length === 0 || chartData.length === 0) {
      console.log('Order Blocks: No data', { orderBlocks, chartDataLength: chartData.length });
      return [];
    }
    
    console.log('Order Blocks: Processing', { orderBlocksCount: orderBlocks.length, chartDataLength: chartData.length });
    
    const matched = orderBlocks.map(ob => {
      // timestamp를 사용하여 해당하는 캔들 인덱스 찾기
      const obTimestamp = new Date(ob.timestamp).getTime();
      
      // 더 넓은 범위로 매칭 시도 (타임프레임에 따라 다른 허용 범위 사용)
      let candleIndex = chartData.findIndex(c => {
        const candleTime = new Date(c.timestamp).getTime();
        // 타임프레임에 따라 다른 허용 범위 사용
        let tolerance;
        if (timeframe === '1m') {
          tolerance = 60000; // 1분
        } else if (timeframe === '5m') {
          tolerance = 300000; // 5분
        } else if (timeframe === '15m') {
          tolerance = 900000; // 15분
        } else if (timeframe === '1h') {
          tolerance = 3600000; // 1시간
        } else if (timeframe === '1d') {
          tolerance = 86400000; // 1일 (일봉은 날짜만 매칭)
        } else {
          tolerance = 86400000; // 기본값: 1일
        }
        return Math.abs(candleTime - obTimestamp) < tolerance;
      });
      
      // 여전히 찾지 못하면 가장 가까운 캔들 찾기
      if (candleIndex === -1) {
        let minDiff = Infinity;
        chartData.forEach((c, idx) => {
          const candleTime = new Date(c.timestamp).getTime();
          const diff = Math.abs(candleTime - obTimestamp);
          if (diff < minDiff) {
            minDiff = diff;
            candleIndex = idx;
          }
        });
      }
      
      if (candleIndex === -1) {
        console.warn('Order Block: Could not match timestamp', { obTimestamp, ob });
        return null;
      }
      
      return {
        ...ob,
        index: candleIndex,
        x: candleIndex,
        y1: ob.low,
        y2: ob.high,
        filled: ob.filled !== undefined ? ob.filled : false, // filled 필드 보존
      };
    }).filter(Boolean);
    
    console.log('Order Blocks: Matched', { matchedCount: matched.length });
    return matched;
  }, [orderBlocks, chartData, timeframe]);

  const fvgAreas = useMemo(() => {
    if (!fvgZones || fvgZones.length === 0 || chartData.length === 0) {
      console.log('FVG Zones: No data', { fvgZones, chartDataLength: chartData.length });
      return [];
    }
    
    console.log('FVG Zones: Processing', { fvgZonesCount: fvgZones.length, chartDataLength: chartData.length });
    
    const matched = fvgZones.map(fvg => {
      // timestamp를 사용하여 해당하는 캔들 인덱스 찾기
      const fvgTimestamp = new Date(fvg.timestamp).getTime();
      
      // 더 넓은 범위로 매칭 시도 (타임프레임에 따라 다른 허용 범위 사용)
      let candleIndex = chartData.findIndex(c => {
        const candleTime = new Date(c.timestamp).getTime();
        // 타임프레임에 따라 다른 허용 범위 사용
        let tolerance;
        if (timeframe === '1m') {
          tolerance = 60000; // 1분
        } else if (timeframe === '5m') {
          tolerance = 300000; // 5분
        } else if (timeframe === '15m') {
          tolerance = 900000; // 15분
        } else if (timeframe === '1h') {
          tolerance = 3600000; // 1시간
        } else if (timeframe === '1d') {
          tolerance = 86400000; // 1일 (일봉은 날짜만 매칭)
        } else {
          tolerance = 86400000; // 기본값: 1일
        }
        return Math.abs(candleTime - fvgTimestamp) < tolerance;
      });
      
      // 여전히 찾지 못하면 가장 가까운 캔들 찾기
      if (candleIndex === -1) {
        let minDiff = Infinity;
        chartData.forEach((c, idx) => {
          const candleTime = new Date(c.timestamp).getTime();
          const diff = Math.abs(candleTime - fvgTimestamp);
          if (diff < minDiff) {
            minDiff = diff;
            candleIndex = idx;
          }
        });
      }
      
      if (candleIndex === -1) {
        console.warn('FVG Zone: Could not match timestamp', { fvgTimestamp, fvg });
        return null;
      }
      
      return {
        ...fvg,
        index: candleIndex,
        x: candleIndex,
        y1: fvg.low,
        y2: fvg.high,
        filled: fvg.filled !== undefined ? fvg.filled : false, // filled 필드 보존
        fill_ratio: fvg.fill_ratio !== undefined ? fvg.fill_ratio : (fvg.filled ? 1.0 : 0.0), // fill_ratio 필드 보존
      };
    }).filter(Boolean);
    
    console.log('FVG Zones: Matched', { matchedCount: matched.length });
    return matched;
  }, [fvgZones, chartData, timeframe]);

  // 스윙 포인트를 차트 데이터와 매칭
  const swingPointMarkers = useMemo(() => {
    if (!swingPoints || swingPoints.length === 0 || chartData.length === 0) return [];
    
    return swingPoints.map(sp => {
      // timestamp를 사용하여 해당하는 캔들 인덱스 찾기
      const spTimestamp = new Date(sp.timestamp).getTime();
      // 타임프레임에 따라 다른 허용 범위 사용
      let tolerance;
      if (timeframe === '1m') {
        tolerance = 60000; // 1분
      } else if (timeframe === '5m') {
        tolerance = 300000; // 5분
      } else if (timeframe === '15m') {
        tolerance = 900000; // 15분
      } else if (timeframe === '1h') {
        tolerance = 3600000; // 1시간
      } else if (timeframe === '1d') {
        tolerance = 86400000; // 1일 (일봉은 날짜만 매칭)
      } else {
        tolerance = 86400000; // 기본값: 1일
      }
      
      const candleIndex = chartData.findIndex(c => {
        const candleTime = new Date(c.timestamp).getTime();
        return Math.abs(candleTime - spTimestamp) < tolerance;
      });
      
      if (candleIndex === -1) return null;
      
      return {
        ...sp,
        index: candleIndex,
        price: sp.price,
        pattern: sp.pattern, // HH, HL, LH, LL
      };
    }).filter(Boolean);
  }, [swingPoints, chartData]);

  // Order Block과 FVG를 그리는 커스텀 컴포넌트 (전체 차트에 한 번만 렌더링)
  const OrderBlockAndFVGRenderer = (props) => {
    const { width, height } = props;
    
    console.log('OrderBlockAndFVGRenderer called:', { width, height, chartDataLength: chartData.length, orderBlockAreasLength: orderBlockAreas?.length, fvgAreasLength: fvgAreas?.length });
    
    if (!width || !height || chartData.length === 0) {
      console.log('OrderBlockAndFVGRenderer: Early return', { width, height, chartDataLength: chartData.length });
      return null;
    }
    
    // ComposedChart의 margin 값과 일치시켜야 함: { top: 5, right: 30, left: 60, bottom: 0 }
    const marginTop = 5;
    const marginBottom = 0;
    const marginLeft = 60;
    const marginRight = 30;
    
    const chartAreaHeight = height - marginTop - marginBottom;
    const chartAreaWidth = width - marginLeft - marginRight;
    const { min, max } = priceRange;
    
    // Y 좌표 계산 함수 (가격 값을 Y 좌표로 변환)
    // Recharts의 YAxis domain과 일치시켜야 함
    const getY = (priceValue) => {
      if (max === min) return marginTop + chartAreaHeight / 2;
      const ratio = (priceValue - min) / (max - min);
      // SVG 좌표계: 위가 0이므로 반대로 계산
      return marginTop + (chartAreaHeight * (1 - ratio));
    };
    
    // X 좌표 계산 함수 (인덱스를 X 좌표로 변환)
    // X축은 category 타입이므로 각 데이터 포인트가 균등하게 분배됨
    const getX = (index) => {
      if (chartData.length === 0) return marginLeft;
      const barWidth = chartAreaWidth / chartData.length;
      // 각 바의 중심점 계산
      return marginLeft + (index * barWidth) + (barWidth / 2);
    };
    
    const barWidth = chartAreaWidth / chartData.length;
    
    return (
      <g>
        {/* 스윙 포인트 마커 렌더링 (HH, HL, LL, LH) */}
        {swingPointMarkers.map((sp, idx) => {
          const spX = getX(sp.index);
          const spY = getY(sp.price);
          
          // 패턴에 따른 색상 및 스타일
          let color, bgColor, label;
          if (sp.pattern === "HH") {
            color = "#22c55e"; // 초록
            bgColor = "#dcfce7";
            label = "HH";
          } else if (sp.pattern === "HL") {
            color = "#22c55e"; // 초록
            bgColor = "#dcfce7";
            label = "HL";
          } else if (sp.pattern === "LH") {
            color = "#ef4444"; // 빨강
            bgColor = "#fee2e2";
            label = "LH";
          } else if (sp.pattern === "LL") {
            color = "#ef4444"; // 빨강
            bgColor = "#fee2e2";
            label = "LL";
          } else {
            return null; // 패턴이 없으면 표시하지 않음
          }
          
          // 마커 크기
          const markerSize = 8;
          const labelOffset = sp.type === "high" ? -15 : 15; // 고점은 위, 저점은 아래
          
          return (
            <g key={`swing-${idx}`}>
              {/* 원형 마커 */}
              <circle
                cx={spX}
                cy={spY}
                r={markerSize}
                fill={color}
                stroke="white"
                strokeWidth={2}
              />
              {/* 라벨 배경 */}
              <rect
                x={spX - 12}
                y={spY + labelOffset - 8}
                width={24}
                height={16}
                fill={bgColor}
                stroke={color}
                strokeWidth={1}
                rx={2}
              />
              {/* 라벨 텍스트 */}
              <text
                x={spX}
                y={spY + labelOffset + 4}
                textAnchor="middle"
                fontSize="10"
                fontWeight="bold"
                fill={color}
              >
                {label}
              </text>
            </g>
          );
        })}
        
        {/* Order Blocks 렌더링 */}
        {orderBlockAreas && orderBlockAreas.length > 0 && orderBlockAreas.map((ob, idx) => {
          const obX = getX(ob.index) - barWidth / 2;
          const obY1 = getY(ob.y1); // low 가격
          const obY2 = getY(ob.y2); // high 가격
          const obHeight = Math.abs(obY2 - obY1);
          
          // filled 필드에 따른 색상 및 스타일 결정
          const isFilled = ob.filled === true;
          
          let obColor, obStroke, strokeWidth;
          if (isFilled) {
            // 채워진 OB: 회색 계열, 투명도 감소
            obColor = ob.type === 'BULLISH' 
              ? 'rgba(156, 163, 175, 0.2)' // 회색 연하게
              : 'rgba(156, 163, 175, 0.2)';
            obStroke = 'rgba(107, 114, 128, 0.5)'; // 회색 테두리
            strokeWidth = 1;
          } else {
            // 미채움 OB: 진한 색상, 두꺼운 테두리로 강조
            obColor = ob.type === 'BULLISH' 
              ? 'rgba(34, 197, 94, 0.6)' // 초록색 진하게
              : 'rgba(239, 68, 68, 0.6)'; // 빨간색 진하게
            obStroke = ob.type === 'BULLISH' 
              ? 'rgba(22, 163, 74, 1)' 
              : 'rgba(220, 38, 38, 1)';
            strokeWidth = 3; // 두꺼운 테두리
          }
          
          // 높이가 너무 작으면 최소 높이 보장
          const minHeight = 5;
          const finalHeight = Math.max(obHeight, minHeight);
          const finalY = Math.min(obY1, obY2);
          
          // 좌표가 유효한지 확인
          if (isNaN(obX) || isNaN(finalY) || isNaN(finalHeight) || finalHeight <= 0) {
            return null;
          }
          
          return (
            <g key={`ob-${idx}`} style={{ pointerEvents: 'none' }}>
              {/* 배경 사각형 */}
              <rect
                x={obX}
                y={finalY}
                width={barWidth * 1.5}
                height={finalHeight}
                fill={obColor}
                stroke="none"
              />
              {/* 테두리 */}
              <rect
                x={obX}
                y={finalY}
                width={barWidth * 1.5}
                height={finalHeight}
                fill="none"
                stroke={obStroke}
                strokeWidth={strokeWidth}
                strokeDasharray="0"
              />
              {/* 채움 상태 표시 (미채움인 경우에만) */}
              {!isFilled && (
                <text
                  x={obX + (barWidth * 1.5) / 2}
                  y={finalY + finalHeight / 2}
                  textAnchor="middle"
                  fontSize="10"
                  fontWeight="bold"
                  fill={obStroke}
                  opacity={0.8}
                >
                  {ob.type === 'BULLISH' ? 'OB↑' : 'OB↓'}
                </text>
              )}
            </g>
          );
        })}
        
        {/* FVG Zones 렌더링 */}
        {fvgAreas && fvgAreas.length > 0 && fvgAreas.map((fvg, idx) => {
          const fvgX = getX(fvg.index) - barWidth / 2;
          const fvgY1 = getY(fvg.y1); // low 가격
          const fvgY2 = getY(fvg.y2); // high 가격
          const fvgHeight = Math.abs(fvgY2 - fvgY1);
          
          // fill_ratio 필드 활용 (0.0 ~ 1.0, 없으면 filled 기반으로 추정)
          const fillRatio = fvg.fill_ratio !== undefined ? fvg.fill_ratio : (fvg.filled ? 1.0 : 0.0);
          const isFilled = fvg.filled === true || fillRatio >= 1.0;
          
          // fill_ratio에 따른 투명도 및 색상 계산
          // fill_ratio: 0.0 (완전 미채움) -> 0.5 (진한 보라색)
          // fill_ratio: 0.5 (부분 채움) -> 0.375 (중간 보라색)
          // fill_ratio: 1.0 (완전 채움) -> 0.25 (연한 보라색)
          const baseOpacity = 0.5 - (fillRatio * 0.25); // 0.5 ~ 0.25 범위
          const fvgColor = `rgba(147, 51, 234, ${baseOpacity})`;
          const fvgStroke = fillRatio < 0.5 
            ? 'rgba(147, 51, 234, 1)' // 미채움: 진한 테두리
            : fillRatio < 1.0
            ? 'rgba(147, 51, 234, 0.8)' // 부분 채움: 중간 테두리
            : 'rgba(147, 51, 234, 0.6)'; // 완전 채움: 연한 테두리
          
          // 높이가 너무 작으면 최소 높이 보장
          const minHeight = 5;
          const finalHeight = Math.max(fvgHeight, minHeight);
          const finalY = Math.min(fvgY1, fvgY2);
          
          // 채워진 부분의 높이 계산 (fill_ratio 기반)
          const filledHeight = finalHeight * fillRatio;
          const unfilledHeight = finalHeight - filledHeight;
          
          // 좌표가 유효한지 확인
          if (isNaN(fvgX) || isNaN(finalY) || isNaN(finalHeight) || finalHeight <= 0) {
            return null;
          }
          
          return (
            <g key={`fvg-${idx}`} style={{ pointerEvents: 'none' }}>
              {/* 전체 배경 사각형 */}
              <rect
                x={fvgX}
                y={finalY}
                width={barWidth * 1.5}
                height={finalHeight}
                fill={fvgColor}
                stroke="none"
              />
              
              {/* 부분 채움 시각화: 채워진 부분과 미채움 부분 구분 */}
              {fillRatio > 0 && fillRatio < 1.0 && (
                <>
                  {/* 채워진 부분 (하단) */}
                  <rect
                    x={fvgX}
                    y={finalY + unfilledHeight}
                    width={barWidth * 1.5}
                    height={filledHeight}
                    fill="rgba(147, 51, 234, 0.3)"
                    stroke="none"
                  />
                  {/* 구분선 */}
                  <line
                    x1={fvgX}
                    y1={finalY + unfilledHeight}
                    x2={fvgX + barWidth * 1.5}
                    y2={finalY + unfilledHeight}
                    stroke="rgba(147, 51, 234, 0.8)"
                    strokeWidth={1}
                    strokeDasharray="2 2"
                  />
                </>
              )}
              
              {/* 점선 테두리 */}
              <rect
                x={fvgX}
                y={finalY}
                width={barWidth * 1.5}
                height={finalHeight}
                fill="none"
                stroke={fvgStroke}
                strokeWidth={fillRatio < 0.5 ? 3 : 2} // 미채움은 두꺼운 테두리
                strokeDasharray="4 4"
              />
              
              {/* 채움 비율 표시 (부분 채움인 경우) */}
              {fillRatio > 0 && fillRatio < 1.0 && (
                <text
                  x={fvgX + (barWidth * 1.5) / 2}
                  y={finalY + finalHeight / 2}
                  textAnchor="middle"
                  fontSize="9"
                  fontWeight="bold"
                  fill={fvgStroke}
                  opacity={0.9}
                >
                  {Math.round(fillRatio * 100)}%
                </text>
              )}
              
              {/* 완전 미채움 표시 */}
              {fillRatio === 0 && (
                <text
                  x={fvgX + (barWidth * 1.5) / 2}
                  y={finalY + finalHeight / 2}
                  textAnchor="middle"
                  fontSize="10"
                  fontWeight="bold"
                  fill={fvgStroke}
                  opacity={0.8}
                >
                  FVG
                </text>
              )}
            </g>
          );
        })}
      </g>
    );
  };

  // 거래량 범위 계산
  const volumeRange = useMemo(() => {
    if (!showVolume || chartData.length === 0) return { min: 0, max: 100 };
    
    const volumes = chartData.map(d => d.volume);
    const min = Math.min(...volumes);
    const max = Math.max(...volumes);
    const padding = (max - min) * 0.1;
    
    return {
      min: Math.max(0, min - padding),
      max: max + padding,
    };
  }, [chartData, showVolume]);

  // 거래량 Tooltip
  const VolumeTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="bg-white p-3 border border-gray-300 rounded shadow-lg">
          <p className="font-semibold mb-2">{data.date}</p>
          <div className="text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-gray-500">거래량:</span>
              <span className="font-medium">{data.volume?.toLocaleString()}</span>
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h3 className="text-lg font-semibold mb-4">캔들 차트</h3>
      
      {/* 캔들 차트 (위쪽) */}
      <div className="mb-2">
        <ResponsiveContainer width="100%" height={candleHeight}>
          <ComposedChart
            data={chartData}
            margin={{ top: 5, right: 30, left: 60, bottom: 0 }}
            syncId="candle-chart-sync"
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis
              dataKey="date"
              tick={{ fontSize: 12 }}
              angle={-45}
              textAnchor="end"
              height={60}
              hide={showVolume || showRSI} // 거래량 또는 RSI 차트가 있으면 X축 숨김
              domain={['dataMin', 'dataMax']}
              type="category"
              allowDataOverflow={false}
              interval="preserveStartEnd"
            />
            <YAxis
              yAxisId="price"
              domain={[priceRange.min, priceRange.max]}
              tick={{ fontSize: 12 }}
              tickFormatter={(value) => `${value.toLocaleString()}`}
            />
            <Tooltip 
              content={<CustomTooltip />}
              cursor={{ stroke: '#94a3b8', strokeWidth: 1, strokeDasharray: '3 3' }}
              labelFormatter={(label) => label}
            />
            <Legend />
            
            {/* 캔들스틱 - Bar 차트의 shape prop 사용 */}
            <Bar
              yAxisId="price"
              dataKey="high"
              shape={renderCandleShape}
              name="캔들"
              legendType="none"
              isAnimationActive={false}
            />
            
            {/* 지지선 표시 (최대 5개) - 강도 기반 스타일링 */}
            {support.slice(0, 5).map((level, idx) => {
              // 순서 기반 강도 추정 (앞에 올수록 강함)
              const strength = idx < 2 ? 'strong' : idx < 4 ? 'medium' : 'weak';
              
              // 강도에 따른 스타일 결정
              let strokeColor, strokeWidth, labelText;
              if (strength === 'strong') {
                strokeColor = '#16a34a'; // 진한 초록
                strokeWidth = 3;
                labelText = `지지 ${Math.round(level).toLocaleString()} (강)`;
              } else if (strength === 'medium') {
                strokeColor = '#22c55e'; // 중간 초록
                strokeWidth = 2;
                labelText = `지지 ${Math.round(level).toLocaleString()}`;
              } else {
                strokeColor = '#86efac'; // 연한 초록
                strokeWidth = 1.5;
                labelText = `지지 ${Math.round(level).toLocaleString()}`;
              }
              
              return (
                <ReferenceLine
                  key={`support-${idx}`}
                  yAxisId="price"
                  y={level}
                  stroke={strokeColor}
                  strokeWidth={strokeWidth}
                  strokeDasharray="5 5"
                  label={{ 
                    value: labelText, 
                    position: "right", 
                    fill: strokeColor, 
                    fontSize: strength === 'strong' ? 12 : 11, 
                    fontWeight: strength === 'strong' ? "bold" : "normal" 
                  }}
                />
              );
            })}
            
            {/* 저항선 표시 (최대 5개) - 강도 기반 스타일링 */}
            {resistance.slice(0, 5).map((level, idx) => {
              // 순서 기반 강도 추정 (앞에 올수록 강함)
              const strength = idx < 2 ? 'strong' : idx < 4 ? 'medium' : 'weak';
              
              // 강도에 따른 스타일 결정
              let strokeColor, strokeWidth, labelText;
              if (strength === 'strong') {
                strokeColor = '#dc2626'; // 진한 빨강
                strokeWidth = 3;
                labelText = `저항 ${Math.round(level).toLocaleString()} (강)`;
              } else if (strength === 'medium') {
                strokeColor = '#ef4444'; // 중간 빨강
                strokeWidth = 2;
                labelText = `저항 ${Math.round(level).toLocaleString()}`;
              } else {
                strokeColor = '#fca5a5'; // 연한 빨강
                strokeWidth = 1.5;
                labelText = `저항 ${Math.round(level).toLocaleString()}`;
              }
              
              return (
                <ReferenceLine
                  key={`resistance-${idx}`}
                  yAxisId="price"
                  y={level}
                  stroke={strokeColor}
                  strokeWidth={strokeWidth}
                  strokeDasharray="5 5"
                  label={{ 
                    value: labelText, 
                    position: "right", 
                    fill: strokeColor, 
                    fontSize: strength === 'strong' ? 12 : 11, 
                    fontWeight: strength === 'strong' ? "bold" : "normal" 
                  }}
                />
              );
            })}
            
            {/* Order Block, FVG, 스윙 포인트는 Customized로 렌더링 (정확한 좌표 매칭) */}
            <Customized component={OrderBlockAndFVGRenderer} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      {/* 거래량 차트 (중간) */}
      {showVolume && volumeHeight > 0 && (
        <div className="border-t border-gray-200 pt-2">
          <ResponsiveContainer width="100%" height={volumeHeight}>
            <ComposedChart
              data={chartData}
              margin={{ top: 10, right: 30, left: 60, bottom: 0 }}
              syncId="candle-chart-sync"
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 12 }}
                angle={-45}
                textAnchor="end"
                height={60}
                hide={showRSI} // RSI 차트가 있으면 X축 숨김
                domain={['dataMin', 'dataMax']}
                type="category"
                allowDataOverflow={false}
                interval="preserveStartEnd"
              />
              <YAxis
                yAxisId="volume"
                domain={[volumeRange.min, volumeRange.max]}
                tick={{ fontSize: 13 }}
                tickFormatter={(value) => `${(value / 1000).toFixed(0)}K`}
                width={60}
                padding={{ top: 10, bottom: 10 }}
              />
              <Tooltip content={<VolumeTooltip />} />
              
              {/* 거래량 바 차트 - 등락 색상 적용 */}
              <Bar
                yAxisId="volume"
                dataKey="volume"
                name="거래량"
                radius={[2, 2, 0, 0]}
                shape={(props) => {
                  const { payload, x, y, width, height } = props;
                  // 거래량 증가/감소에 따라 색상 결정
                  const fillColor = payload.isVolumeUp ? '#ef4444' : '#3b82f6'; // 증가: 빨강, 감소: 파랑
                  return (
                    <rect
                      x={x}
                      y={y}
                      width={width}
                      height={height}
                      fill={fillColor}
                      opacity={0.7}
                    />
                  );
                }}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* RSI 차트 (아래쪽) */}
      {showRSI && rsiHeight > 0 && (
        <div className="border-t border-gray-200 pt-2">
          <ResponsiveContainer width="100%" height={rsiHeight}>
            <ComposedChart
              data={chartData}
              margin={{ top: 15, right: 30, left: 60, bottom: 15 }}
              syncId="candle-chart-sync"
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 12 }}
                angle={-45}
                textAnchor="end"
                height={60}
                domain={['dataMin', 'dataMax']}
                type="category"
                allowDataOverflow={false}
                interval="preserveStartEnd"
              />
              <YAxis
                yAxisId="rsi"
                domain={[0, 100]}
                tick={{ fontSize: 13 }}
                tickFormatter={(value) => `${value}`}
                width={60}
                padding={{ top: 15, bottom: 15 }}
                interval={0}
              />
              <Tooltip 
                content={({ active, payload }) => {
                  if (active && payload && payload.length) {
                    const data = payload[0].payload;
                    return (
                      <div className="bg-white p-3 border border-gray-300 rounded shadow-lg">
                        <p className="font-semibold mb-2">{data.date}</p>
                        <div className="text-sm space-y-1">
                          <div className="flex justify-between gap-4">
                            <span className="text-gray-500">RSI(14):</span>
                            <span className={`font-medium ${
                              data.rsi >= 70 ? 'text-red-600' : 
                              data.rsi <= 30 ? 'text-blue-600' : 
                              'text-gray-700'
                            }`}>
                              {data.rsi ? data.rsi.toFixed(2) : 'N/A'}
                            </span>
                          </div>
                          {data.rsiSignal !== null && (
                            <div className="flex justify-between gap-4">
                              <span className="text-gray-500">Signal(6):</span>
                              <span className="font-medium text-orange-600">
                                {data.rsiSignal ? data.rsiSignal.toFixed(2) : 'N/A'}
                              </span>
                            </div>
                          )}
                        </div>
                      </div>
                    );
                  }
                  return null;
                }}
              />
              
              {/* RSI 기준선 (70, 50, 30) */}
              <ReferenceArea yAxisId="rsi" y1={70} y2={100} fill="rgba(239, 68, 68, 0.1)" />
              <ReferenceArea yAxisId="rsi" y1={30} y2={0} fill="rgba(59, 130, 246, 0.1)" />
              
              {/* RSI 라인 차트 */}
              <Line
                yAxisId="rsi"
                type="monotone"
                dataKey="rsi"
                stroke="#8b5cf6"
                strokeWidth={2}
                dot={false}
                name="RSI(14)"
              />
              
              {/* RSI Signal 라인 차트 */}
              <Line
                yAxisId="rsi"
                type="monotone"
                dataKey="rsiSignal"
                stroke="#f97316"
                strokeWidth={2}
                dot={false}
                name="Signal(6)"
                strokeDasharray="5 5"
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
};

export default CandleChart;
