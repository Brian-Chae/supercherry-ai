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
  Scatter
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

const CandleChart = ({ candles, timeframe, showVolume = true, showRSI = true, showMACD = true, height = 800, orderBlocks = [], fvgZones = [], support = [], resistance = [], swingPoints = [] }) => {
  // 높이 분할: 캔들 차트 67.5%, 거래량 차트 20%, RSI 차트 40%, MACD 차트 40%
  const candleHeight = showVolume || showRSI || showMACD ? Math.floor(height * 0.675) : height;
  const volumeHeight = showVolume ? Math.floor(height * 0.2) : 0;
  const rsiHeight = showRSI ? Math.floor(height * 0.4) : 0;
  const macdHeight = showMACD ? Math.floor(height * 0.4) : 0;

  // 캔들 데이터를 차트 형식으로 변환
  const chartData = useMemo(() => {
    if (!candles || candles.length === 0) return [];
    
    const mapped = candles.map((candle, index) => {
      const date = new Date(candle.timestamp);
      const dateStr = formatDate(date, timeframe);
      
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
        // DB에서 받은 기술 지표 값 직접 사용
        rsi: candle.rsi_14 || null,
        ema10: candle.ema_10 || null,
        ema20: candle.ema_20 || null,
        ema50: candle.ema_50 || null,
        atr: candle.atr_14 || null,
        macdLine: candle.macd_line || null,
        macdSignal: candle.macd_signal || null,
        macdHistogram: candle.macd_histogram || null,
        bbUpper: candle.bb_upper || null,
        bbMiddle: candle.bb_middle || null,
        bbLower: candle.bb_lower || null,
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
    
    return mapped;
  }, [candles, timeframe]);

  // 가격 범위 계산 (5% padding 적용, EMA 및 볼린저밴드 값도 포함)
  const priceRange = useMemo(() => {
    if (chartData.length === 0) return { min: 0, max: 100 };
    
    const prices = chartData.flatMap(d => {
      const values = [d.high, d.low];
      // EMA 값도 가격 범위에 포함
      if (d.ema10 !== null) values.push(d.ema10);
      if (d.ema20 !== null) values.push(d.ema20);
      if (d.ema50 !== null) values.push(d.ema50);
      // 볼린저밴드 값도 가격 범위에 포함
      if (d.bbUpper !== null) values.push(d.bbUpper);
      if (d.bbLower !== null) values.push(d.bbLower);
      return values;
    });
    const rawMin = Math.min(...prices);
    const rawMax = Math.max(...prices);
    const padding = (rawMax - rawMin) * 0.05; // 5% padding
    
    return {
      min: Math.max(0, rawMin - padding),
      max: rawMax + padding,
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
      <div className="bg-black border border-gray-700 rounded shadow-lg max-w-xs text-white">
        <p className="font-semibold mb-2 text-white">{data.date}</p>
        <div className="space-y-1 text-sm">
          <div className="flex justify-between gap-4">
            <span className="text-gray-400">시가:</span>
            <span className="font-medium text-white">{data.open?.toLocaleString()}원</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-400">고가:</span>
            <span className="font-medium text-red-400">{data.high?.toLocaleString()}원</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-400">저가:</span>
            <span className="font-medium text-blue-400">{data.low?.toLocaleString()}원</span>
          </div>
          <div className="flex justify-between gap-4">
            <span className="text-gray-400">종가:</span>
            <span className={`font-medium ${data.isUp ? 'text-red-400' : 'text-blue-400'}`}>
              {data.close?.toLocaleString()}원
            </span>
          </div>
          {showVolume && (
            <div className="flex justify-between gap-4 border-t border-gray-700 pt-1 mt-1">
              <span className="text-gray-400">거래량:</span>
              <span className="font-medium text-white">{data.volume?.toLocaleString()}</span>
            </div>
          )}
          
          {/* EMA 값 표시 */}
          {(data.ema10 !== null || data.ema20 !== null || data.ema50 !== null) && (
            <div className="border-t border-gray-700 pt-2 mt-2">
              <p className="font-semibold text-xs mb-1 text-gray-300">이동평균선 (EMA)</p>
              <div className="space-y-0.5 text-xs">
                {data.ema10 !== null && (
                  <div className="flex justify-between gap-4">
                    <span className="text-purple-400">EMA(10):</span>
                    <span className="font-medium text-purple-300">{data.ema10?.toLocaleString()}원</span>
                  </div>
                )}
                {data.ema20 !== null && (
                  <div className="flex justify-between gap-4">
                    <span className="text-orange-400">EMA(20):</span>
                    <span className="font-medium text-orange-300">{data.ema20?.toLocaleString()}원</span>
                  </div>
                )}
                {data.ema50 !== null && (
                  <div className="flex justify-between gap-4">
                    <span className="text-green-400">EMA(50):</span>
                    <span className="font-medium text-green-300">{data.ema50?.toLocaleString()}원</span>
                  </div>
                )}
              </div>
            </div>
          )}
          
          {/* 볼린저밴드 값 표시 */}
          {(data.bbUpper !== null || data.bbMiddle !== null || data.bbLower !== null) && (
            <div className="border-t border-gray-700 pt-2 mt-2">
              <p className="font-semibold text-xs mb-1 text-gray-300">볼린저밴드 (20,2)</p>
              <div className="space-y-0.5 text-xs">
                {data.bbUpper !== null && (
                  <div className="flex justify-between gap-4">
                    <span className="text-gray-400">상단:</span>
                    <span className="font-medium text-gray-300">{data.bbUpper?.toLocaleString()}원</span>
                  </div>
                )}
                {data.bbMiddle !== null && (
                  <div className="flex justify-between gap-4">
                    <span className="text-gray-400">중간:</span>
                    <span className="font-medium text-gray-300">{data.bbMiddle?.toLocaleString()}원</span>
                  </div>
                )}
                {data.bbLower !== null && (
                  <div className="flex justify-between gap-4">
                    <span className="text-gray-400">하단:</span>
                    <span className="font-medium text-gray-300">{data.bbLower?.toLocaleString()}원</span>
                  </div>
                )}
              </div>
            </div>
          )}
          
          {/* Order Block 정보 */}
          {relatedOB && (
            <div className="border-t border-gray-700 pt-2 mt-2">
              <p className="font-semibold text-xs mb-1 text-gray-300">
                Order Block ({relatedOB.type === 'BULLISH' ? '상승' : '하락'})
              </p>
              <div className="space-y-0.5 text-xs">
                <div className="flex justify-between gap-4">
                  <span className="text-gray-400">상단:</span>
                  <span className="font-medium text-white">{Math.round(relatedOB.y2).toLocaleString()}원</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-gray-400">하단:</span>
                  <span className="font-medium text-white">{Math.round(relatedOB.y1).toLocaleString()}원</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-gray-400">상태:</span>
                  <span className={`font-medium ${relatedOB.filled ? 'text-gray-500' : 'text-green-400'}`}>
                    {relatedOB.filled ? '채움됨' : '미채움'}
                  </span>
                </div>
              </div>
            </div>
          )}
          
          {/* FVG 정보 */}
          {relatedFVG && (
            <div className="border-t border-gray-700 pt-2 mt-2">
              <p className="font-semibold text-xs mb-1 text-purple-300">
                FVG ({relatedFVG.type === 'BULLISH' ? '상승' : '하락'})
              </p>
              <div className="space-y-0.5 text-xs">
                <div className="flex justify-between gap-4">
                  <span className="text-gray-400">상단:</span>
                  <span className="font-medium text-white">{Math.round(relatedFVG.y2).toLocaleString()}원</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-gray-400">하단:</span>
                  <span className="font-medium text-white">{Math.round(relatedFVG.y1).toLocaleString()}원</span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-gray-400">채움 비율:</span>
                  <span className={`font-medium ${
                    relatedFVG.fill_ratio === 0 ? 'text-purple-400' : 
                    relatedFVG.fill_ratio < 1 ? 'text-orange-400' : 
                    'text-gray-500'
                  }`}>
                    {Math.round((relatedFVG.fill_ratio || 0) * 100)}%
                  </span>
                </div>
                <div className="flex justify-between gap-4">
                  <span className="text-gray-400">상태:</span>
                  <span className={`font-medium ${
                    relatedFVG.filled || (relatedFVG.fill_ratio || 0) >= 1 ? 'text-gray-500' : 'text-purple-400'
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

  // Scatter의 shape prop으로 캔들 렌더링
  const renderCandleScatter = (props) => {
    const { cx, cy, payload } = props;
    
    if (!payload || payload.high == null || payload.low == null || payload.open == null || payload.close == null) {
      return null;
    }
    
    const { high, low, open, close, isUp } = payload;
    
    // cy는 high 값의 Y 좌표
    // Recharts의 yAxis domain이 [priceRange.min, priceRange.max]로 설정되어 있으므로
    // 각 가격의 Y 좌표를 계산할 수 있습니다
    
    const priceRange_local = priceRange.max - priceRange.min;
    const pixelPerPrice = candleHeight / priceRange_local;
    
    // cy는 high의 y 좌표이므로, 이를 기준으로 다른 가격의 Y 좌표 계산
    const highY = cy;
    const lowY = cy + (high - low) * pixelPerPrice;
    const openY = cy + (high - open) * pixelPerPrice;
    const closeY = cy + (high - close) * pixelPerPrice;
    
    // 캔들 스타일
    const candleWidth = 8;
    const candleX = cx - candleWidth / 2;
    
    const color = isUp ? '#ef4444' : '#3b82f6';
    const strokeColor = isUp ? '#dc2626' : '#2563eb';
    
    const bodyTop = Math.min(openY, closeY);
    const bodyBottom = Math.max(openY, closeY);
    const bodyHeight = Math.max(1, bodyBottom - bodyTop);
    
    return (
      <g>
        {/* 위꼬리 */}
        <line
          x1={cx}
          y1={highY}
          x2={cx}
          y2={bodyTop}
          stroke={color}
          strokeWidth={1.5}
        />
        {/* 아래꼬리 */}
        <line
          x1={cx}
          y1={bodyBottom}
          x2={cx}
          y2={lowY}
          stroke={color}
          strokeWidth={1.5}
        />
        {/* 몸통 */}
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
      <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
        <p className="text-gray-400 text-center py-8">캔들 데이터가 없습니다.</p>
      </div>
    );
  }

  // Order Block과 FVG를 차트 데이터와 매칭
  const orderBlockAreas = useMemo(() => {
    if (!orderBlocks || orderBlocks.length === 0 || chartData.length === 0) {
      return [];
    }
    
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
      
      if (candleIndex === -1 || candleIndex >= chartData.length) {
        console.warn('Order Block: Could not match timestamp or index out of range', { 
          obTimestamp, 
          ob,
          candleIndex,
          chartDataLength: chartData.length
        });
        return null;
      }
      
      // 인덱스가 차트 데이터 범위 내에 있는지 확인
      if (candleIndex < 0 || candleIndex >= chartData.length) {
        console.warn('Order Block: Index out of range', {
          candleIndex,
          chartDataLength: chartData.length,
          ob
        });
        return null;
      }
      
      const result = {
        ...ob,
        index: candleIndex,
        x: candleIndex,
        y1: parseFloat(ob.low),
        y2: parseFloat(ob.high),
        filled: ob.filled !== undefined ? ob.filled : false, // filled 필드 보존
      };
      
      return result;
    }).filter(Boolean);
    
    return matched;
  }, [orderBlocks, chartData, timeframe]);

  const fvgAreas = useMemo(() => {
    if (!fvgZones || fvgZones.length === 0 || chartData.length === 0) {
      return [];
    }
    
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
      
      if (candleIndex === -1 || candleIndex >= chartData.length) {
        console.warn('FVG Zone: Could not match timestamp or index out of range', { 
          fvgTimestamp, 
          fvg,
          candleIndex,
          chartDataLength: chartData.length
        });
        return null;
      }
      
      // 인덱스가 차트 데이터 범위 내에 있는지 확인
      if (candleIndex < 0 || candleIndex >= chartData.length) {
        console.warn('FVG Zone: Index out of range', {
          candleIndex,
          chartDataLength: chartData.length,
          fvg
        });
        return null;
      }
      
      const result = {
        ...fvg,
        index: candleIndex,
        x: candleIndex,
        y1: parseFloat(fvg.low),
        y2: parseFloat(fvg.high),
        filled: fvg.filled !== undefined ? fvg.filled : false, // filled 필드 보존
        fill_ratio: fvg.fill_ratio !== undefined ? fvg.fill_ratio : (fvg.filled ? 1.0 : 0.0), // fill_ratio 필드 보존
      };
      
      return result;
    }).filter(Boolean);
    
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
  }, [swingPoints, chartData, timeframe]);

  // 스윙 포인트를 차트 데이터에 병합
  const chartDataWithSwingPoints = useMemo(() => {
    return chartData.map((candle, idx) => {
      // 해당 캔들에 스윙 포인트가 있는지 확인
      const swingPoint = swingPointMarkers.find(sp => {
        const spTime = new Date(sp.timestamp).getTime();
        const candleTime = new Date(candle.timestamp).getTime();
        return Math.abs(candleTime - spTime) < 60000; // 1분 이내
      });

      return {
        ...candle,
        swingPointPrice: swingPoint ? swingPoint.price : null,
        swingPointType: swingPoint ? swingPoint.type : null,
        swingPointPattern: swingPoint ? swingPoint.pattern : null,
      };
    });
  }, [chartData, swingPointMarkers]);

  // 스윙 포인트 마커를 위한 커스텀 Dot 컴포넌트
  const SwingPointDot = (props) => {
    const { cx, cy, payload } = props;
    if (!payload || !payload.swingPointPrice) return null;

    const { swingPointPattern, swingPointType } = payload;

    let color, bgColor, label;
    if (swingPointPattern === "HH" || swingPointPattern === "HL") {
      color = "#22c55e";
      bgColor = "#1a2e1a";
      label = swingPointPattern;
    } else if (swingPointPattern === "LH" || swingPointPattern === "LL") {
      color = "#ef4444";
      bgColor = "#2e1a1a";
      label = swingPointPattern;
    } else {
      return null;
    }

    const markerSize = 8;
    const labelOffsetY = swingPointType === "high" ? -25 : 25;

    return (
      <g>
        <circle
          cx={cx}
          cy={cy}
          r={markerSize}
          fill={color}
          stroke="white"
          strokeWidth={2}
        />
        <rect
          x={cx - 12}
          y={cy + labelOffsetY - 8}
          width={24}
          height={16}
          fill={bgColor}
          stroke={color}
          strokeWidth={1}
          rx={2}
        />
        <text
          x={cx}
          y={cy + labelOffsetY + 4}
          textAnchor="middle"
          fontSize="10"
          fontWeight="bold"
          fill={color}
        >
          {label}
        </text>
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

  // MACD 범위 계산
  const macdRange = useMemo(() => {
    if (!showMACD || chartData.length === 0) return { min: -10, max: 10 };
    
    const macdValues = chartData.flatMap(d => {
      const values = [];
      if (d.macdLine !== null) values.push(d.macdLine);
      if (d.macdSignal !== null) values.push(d.macdSignal);
      if (d.macdHistogram !== null) values.push(d.macdHistogram);
      return values;
    });
    
    if (macdValues.length === 0) return { min: -10, max: 10 };
    
    const min = Math.min(...macdValues);
    const max = Math.max(...macdValues);
    const padding = Math.max(Math.abs(max), Math.abs(min)) * 0.1;
    
    return {
      min: min - padding,
      max: max + padding,
    };
  }, [chartData, showMACD]);

  // 거래량 Tooltip
  const VolumeTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      return (
        <div className="bg-black p-3 border border-gray-700 rounded shadow-lg text-white">
          <p className="font-semibold mb-2 text-white">{data.date}</p>
          <div className="text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-gray-400">거래량:</span>
              <span className="font-medium text-white">{data.volume?.toLocaleString()}</span>
            </div>
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
      <h3 className="text-lg font-semibold mb-4 text-white">캔들 차트</h3>
      
      {/* 캔들 차트 (위쪽) */}
      <div className="mb-2">
        <ResponsiveContainer width="100%" height={candleHeight}>
          <ComposedChart
            data={chartDataWithSwingPoints}
            margin={{ top: 5, right: 30, left: 60, bottom: 0 }}
            syncId="candle-chart-sync"
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis
              dataKey="date"
              tick={{ fontSize: 12, fill: '#9ca3af' }}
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
              tick={{ fontSize: 12, fill: '#9ca3af' }}
              tickFormatter={(value) => `${value.toLocaleString()}`}
            />
            <Tooltip 
              content={<CustomTooltip />}
              cursor={{ stroke: '#6b7280', strokeWidth: 1, strokeDasharray: '3 3' }}
              labelFormatter={(label) => label}
            />
            <Legend />
            
            {/* Scatter로 캔들 렌더링 */}
            <Scatter
              yAxisId="price"
              dataKey="high"
              shape={renderCandleScatter}
              isAnimationActive={false}
              legendType="none"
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
            
            {/* Order Block을 ReferenceArea로 렌더링 */}
            {orderBlockAreas && orderBlockAreas.length > 0 && orderBlockAreas.map((ob, idx) => {
              const isFilled = ob.filled === true;
              const obColor = isFilled
                ? 'rgba(156, 163, 175, 0.3)'
                : (ob.type === 'BULLISH' ? 'rgba(34, 197, 94, 0.5)' : 'rgba(239, 68, 68, 0.5)');
              const obStroke = isFilled
                ? 'rgba(107, 114, 128, 0.7)'
                : (ob.type === 'BULLISH' ? 'rgba(22, 163, 74, 1)' : 'rgba(220, 38, 38, 1)');

              return (
                <ReferenceArea
                  key={`ob-${idx}`}
                  yAxisId="price"
                  x1={chartDataWithSwingPoints[ob.index]?.date}
                  x2={chartDataWithSwingPoints[chartDataWithSwingPoints.length - 1]?.date}
                  y1={ob.y1}
                  y2={ob.y2}
                  fill={obColor}
                  fillOpacity={isFilled ? 0.3 : 0.6}
                  stroke={obStroke}
                  strokeWidth={1}
                  label={!isFilled ? {
                    value: ob.type === 'BULLISH' ? 'OB↑' : 'OB↓',
                    position: 'insideTopLeft',
                    fill: obStroke,
                    fontSize: 12,
                    fontWeight: 'bold'
                  } : null}
                />
              );
            })}
            
            {/* FVG를 ReferenceArea로 렌더링 */}
            {fvgAreas && fvgAreas.length > 0 && fvgAreas.map((fvg, idx) => {
              const fillRatio = fvg.fill_ratio !== undefined ? fvg.fill_ratio : (fvg.filled ? 1.0 : 0.0);
              const baseOpacity = 0.7 - (fillRatio * 0.4);
              const fvgColor = 'rgba(147, 51, 234, 1)';

              return (
                <ReferenceArea
                  key={`fvg-${idx}`}
                  yAxisId="price"
                  x1={chartDataWithSwingPoints[fvg.index]?.date}
                  x2={chartDataWithSwingPoints[chartDataWithSwingPoints.length - 1]?.date}
                  y1={fvg.y1}
                  y2={fvg.y2}
                  fill={fvgColor}
                  fillOpacity={baseOpacity * 0.4}
                  stroke={fvgColor}
                  strokeWidth={1}
                  label={fillRatio === 0 ? {
                    value: 'FVG',
                    position: 'insideTopLeft',
                    fill: fvgColor,
                    fontSize: 11,
                    fontWeight: 'bold'
                  } : fillRatio > 0 && fillRatio < 1.0 ? {
                    value: `${Math.round(fillRatio * 100)}%`,
                    position: 'insideTopLeft',
                    fill: fvgColor,
                    fontSize: 10,
                    fontWeight: 'bold'
                  } : null}
                />
              );
            })}
            
            {/* 스윙 포인트 마커 */}
            <Line
              yAxisId="price"
              dataKey="swingPointPrice"
              stroke="transparent"
              dot={<SwingPointDot />}
              legendType="none"
              isAnimationActive={false}
              connectNulls={false}
            />
            
            {/* EMA 라인 추가 (DB에서 받은 값) */}
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="ema10"
              stroke="#a855f7"
              strokeWidth={1.5}
              dot={false}
              name="EMA(10)"
              isAnimationActive={false}
              connectNulls={true}
            />
            
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="ema20"
              stroke="#f59e0b"
              strokeWidth={2}
              dot={false}
              name="EMA(20)"
              isAnimationActive={false}
              connectNulls={true}
            />
            
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="ema50"
              stroke="#10b981"
              strokeWidth={2}
              dot={false}
              name="EMA(50)"
              isAnimationActive={false}
              connectNulls={true}
            />
            
            {/* 볼린저밴드 (20, 2) */}
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="bbUpper"
              stroke="#94a3b8"
              strokeWidth={1.5}
              dot={false}
              name="BB Upper(20,2)"
              isAnimationActive={false}
              connectNulls={true}
            />
            
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="bbMiddle"
              stroke="#64748b"
              strokeWidth={1.5}
              strokeDasharray="5 5"
              dot={false}
              name="BB Middle(20)"
              isAnimationActive={false}
              connectNulls={true}
            />
            
            <Line
              yAxisId="price"
              type="monotone"
              dataKey="bbLower"
              stroke="#94a3b8"
              strokeWidth={1.5}
              dot={false}
              name="BB Lower(20,2)"
              isAnimationActive={false}
              connectNulls={true}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      {/* 거래량 차트 (중간) */}
      {showVolume && volumeHeight > 0 && (
        <div className="border-t border-gray-800 pt-2">
          <ResponsiveContainer width="100%" height={volumeHeight}>
            <ComposedChart
              data={chartData}
              margin={{ top: 10, right: 30, left: 60, bottom: 0 }}
              syncId="candle-chart-sync"
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 12, fill: '#9ca3af' }}
                angle={-45}
                textAnchor="end"
                height={60}
                hide={showRSI || showMACD} // RSI 또는 MACD 차트가 있으면 X축 숨김
                domain={['dataMin', 'dataMax']}
                type="category"
                allowDataOverflow={false}
                interval="preserveStartEnd"
              />
              <YAxis
                yAxisId="volume"
                domain={[volumeRange.min, volumeRange.max]}
                tick={{ fontSize: 13, fill: '#9ca3af' }}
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

      {/* RSI 차트 */}
      {showRSI && rsiHeight > 0 && (
        <div className="border-t border-gray-800 pt-2">
          <ResponsiveContainer width="100%" height={rsiHeight}>
            <ComposedChart
              data={chartData}
              margin={{ top: 10, right: 30, left: 60, bottom: 10 }}
              syncId="candle-chart-sync"
              key={`rsi-${chartData.length > 0 ? chartData[chartData.length - 1]?.timestamp : 'empty'}`}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 12, fill: '#9ca3af' }}
                angle={-45}
                textAnchor="end"
                height={60}
                hide={showMACD} // MACD 차트가 있으면 X축 숨김
                domain={['dataMin', 'dataMax']}
                type="category"
                allowDataOverflow={false}
                interval="preserveStartEnd"
              />
              <YAxis
                yAxisId="rsi"
                domain={[0, 100]}
                tick={{ fontSize: 13, fill: '#9ca3af' }}
                tickFormatter={(value) => `${value}`}
                width={60}
                padding={{ top: 5, bottom: 5 }}
                interval={0}
              />
              <Legend 
                verticalAlign="top"
                height={24}
                iconType="line"
                wrapperStyle={{ fontSize: '12px' }}
              />
              <Tooltip 
                content={({ active, payload }) => {
                  if (active && payload && payload.length) {
                    const data = payload[0].payload;
                    return (
                      <div className="bg-black p-3 border border-gray-700 rounded shadow-lg text-white">
                        <p className="font-semibold mb-2 text-white">{data.date}</p>
                        <div className="text-sm space-y-1">
                          <div className="flex justify-between gap-4">
                            <span className="text-gray-400">RSI(14):</span>
                            <span className={`font-medium ${
                              data.rsi >= 70 ? 'text-red-400' : 
                              data.rsi <= 30 ? 'text-blue-400' : 
                              'text-gray-300'
                            }`}>
                              {data.rsi ? data.rsi.toFixed(2) : 'N/A'}
                            </span>
                          </div>
                        </div>
                      </div>
                    );
                  }
                  return null;
                }}
              />
              
              {/* RSI 기준선 (70, 50, 30) */}
              {/* RSI 70 이상: 옅은 빨간색 백그라운드 */}
              <ReferenceArea yAxisId="rsi" y1={70} y2={100} fill="rgba(239, 68, 68, 0.2)" />
              {/* RSI 30 미만: 옅은 파란색 백그라운드 */}
              <ReferenceArea yAxisId="rsi" y1={0} y2={30} fill="rgba(59, 130, 246, 0.2)" />
              
              {/* RSI 수평선 (70, 50, 30) */}
              <ReferenceLine yAxisId="rsi" y={70} stroke="#ef4444" strokeWidth={1.5} strokeDasharray="5 5" />
              <ReferenceLine yAxisId="rsi" y={50} stroke="#9ca3af" strokeWidth={1} strokeDasharray="5 5" />
              <ReferenceLine yAxisId="rsi" y={30} stroke="#3b82f6" strokeWidth={1.5} strokeDasharray="5 5" />
              
              {/* RSI 라인 차트 */}
              <Line
                yAxisId="rsi"
                type="monotone"
                dataKey="rsi"
                stroke="#8b5cf6"
                strokeWidth={2}
                dot={false}
                name="RSI(14)"
                connectNulls={true}
                isAnimationActive={false}
                animationDuration={0}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* MACD 차트 (맨 아래) */}
      {showMACD && macdHeight > 0 && (
        <div className="border-t border-gray-800 pt-2">
          <ResponsiveContainer width="100%" height={macdHeight}>
            <ComposedChart
              data={chartData}
              margin={{ top: 10, right: 30, left: 60, bottom: 10 }}
              syncId="candle-chart-sync"
              key={`macd-${chartData.length > 0 ? chartData[chartData.length - 1]?.timestamp : 'empty'}`}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 12, fill: '#9ca3af' }}
                angle={-45}
                textAnchor="end"
                height={60}
                domain={['dataMin', 'dataMax']}
                type="category"
                allowDataOverflow={false}
                interval="preserveStartEnd"
              />
              <YAxis
                yAxisId="macd"
                domain={[macdRange.min, macdRange.max]}
                tick={{ fontSize: 13, fill: '#9ca3af' }}
                tickFormatter={(value) => value.toFixed(2)}
                width={60}
                padding={{ top: 5, bottom: 5 }}
              />
              <Legend 
                verticalAlign="top"
                height={24}
                iconType="line"
                wrapperStyle={{ fontSize: '12px' }}
              />
              <Tooltip 
                content={({ active, payload }) => {
                  if (active && payload && payload.length) {
                    const data = payload[0].payload;
                    return (
                      <div className="bg-black p-3 border border-gray-700 rounded shadow-lg text-white">
                        <p className="font-semibold mb-2 text-white">{data.date}</p>
                        <div className="text-sm space-y-1">
                          {data.macdLine !== null && (
                            <div className="flex justify-between gap-4">
                              <span className="text-gray-400">MACD(12,26):</span>
                              <span className="font-medium text-blue-400">
                                {data.macdLine.toFixed(4)}
                              </span>
                            </div>
                          )}
                          {data.macdSignal !== null && (
                            <div className="flex justify-between gap-4">
                              <span className="text-gray-400">Signal(9):</span>
                              <span className="font-medium text-orange-400">
                                {data.macdSignal.toFixed(4)}
                              </span>
                            </div>
                          )}
                          {data.macdHistogram !== null && (
                            <div className="flex justify-between gap-4">
                              <span className="text-gray-400">Histogram:</span>
                              <span className={`font-medium ${
                                data.macdHistogram >= 0 ? 'text-green-400' : 'text-red-400'
                              }`}>
                                {data.macdHistogram.toFixed(4)}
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
              
              {/* MACD 0선 */}
              <ReferenceLine yAxisId="macd" y={0} stroke="#94a3b8" strokeWidth={1} />
              
              {/* MACD Histogram (양수) */}
              <Bar
                yAxisId="macd"
                dataKey="macdHistogram"
                name="Histogram"
                fill="#16a34a"
                barSize={20}
                isAnimationActive={false}
                animationDuration={0}
                shape={(props) => {
                  const { payload, x, y, width, height } = props;
                  if (!payload || payload.macdHistogram === null || payload.macdHistogram < 0) return null;
                  
                  return (
                    <rect
                      x={x}
                      y={y}
                      width={width}
                      height={height}
                      fill="#16a34a"
                      opacity={0.85}
                    />
                  );
                }}
              />
              
              {/* MACD Histogram (음수) - 별도 Bar로 표시 */}
              <Bar
                yAxisId="macd"
                dataKey={(data) => data.macdHistogram !== null && data.macdHistogram < 0 ? data.macdHistogram : null}
                name="Histogram-"
                fill="#dc2626"
                barSize={20}
                opacity={0.85}
                legendType="none"
                isAnimationActive={false}
                animationDuration={0}
              />
              
              {/* MACD Line */}
              <Line
                yAxisId="macd"
                type="monotone"
                dataKey="macdLine"
                stroke="#3b82f6"
                strokeWidth={2}
                dot={false}
                name="MACD(12,26)"
                connectNulls={true}
                isAnimationActive={false}
                animationDuration={0}
              />
              
              {/* Signal Line */}
              <Line
                yAxisId="macd"
                type="monotone"
                dataKey="macdSignal"
                stroke="#f97316"
                strokeWidth={2}
                dot={false}
                name="Signal(9)"
                connectNulls={true}
                isAnimationActive={false}
                animationDuration={0}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
};

export default CandleChart;
