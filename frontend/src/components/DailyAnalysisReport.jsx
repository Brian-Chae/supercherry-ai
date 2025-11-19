import React from 'react';
import { ETFSymbols } from '../constants';
import { logger } from '../utils/logger';

const DailyAnalysisReport = ({ analysis, snapshot, symbol, recommendationRatio }) => {
  if (!analysis || !snapshot) {
    return (
      <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
        <p className="text-gray-400 text-center py-8">분석 데이터가 없습니다.</p>
      </div>
    );
  }

  const currentPrice = snapshot.price || 0;
  const trend = snapshot.trend || 'UNKNOWN';
  const rsi = snapshot.rsi;
  const orderBlocks = snapshot.order_blocks || [];
  const fvgZones = snapshot.fvg_zones || [];
  
  // 인버스 ETF 여부 확인
  const isInverse = symbol === ETFSymbols.KODEX_INVERSE;
  
  // 제목 생성
  const getTitle = () => {
    if (symbol === ETFSymbols.KODEX_200) {
      return 'KODEX 200 ETF';
    } else if (symbol === ETFSymbols.KODEX_INVERSE) {
      return 'KODEX 200 인버스 ETF';
    }
    return '일일 거래 전략 분석';
  };
  
  // LLM analysis 결과 추출
  // analysis가 객체인지 확인하고, 필요한 경우 파싱
  let analysisObj = analysis;
  if (typeof analysis === 'string') {
    try {
      analysisObj = JSON.parse(analysis);
    } catch (e) {
      logger.error('[DailyAnalysisReport] analysis 파싱 실패:', e);
      analysisObj = {};
    }
  }
  
  // analysis가 null이나 undefined인 경우 빈 객체로 처리
  if (!analysisObj || typeof analysisObj !== 'object') {
    analysisObj = {};
  }
  
  const marketCondition = analysisObj?.market_condition || '';
  const trendAnalysis = analysisObj?.trend_analysis || '';
  const keyLevels = analysisObj?.key_levels || {};
  const opportunities = analysisObj?.opportunities || [];
  const risks = analysisObj?.risks || [];
  const recommendation = analysisObj?.recommendation || '';

  // LLM 분석 결과가 있는지 확인 (빈 문자열이 아닌 실제 내용이 있는지 확인)
  const hasLLMAnalysis = 
    (marketCondition && marketCondition.trim().length > 0) ||
    (trendAnalysis && trendAnalysis.trim().length > 0) ||
    (recommendation && recommendation.trim().length > 0) ||
    (opportunities && Array.isArray(opportunities) && opportunities.length > 0) ||
    (risks && Array.isArray(risks) && risks.length > 0) ||
    (keyLevels && typeof keyLevels === 'object' && (keyLevels.support || keyLevels.resistance));
  
  // 디버깅 로그
  logger.log('[DailyAnalysisReport] 분석 데이터 확인:', {
    hasAnalysis: !!analysis,
    analysisType: typeof analysis,
    analysisObjType: typeof analysisObj,
    analysisObjKeys: analysisObj ? Object.keys(analysisObj) : [],
    hasMarketCondition: !!(marketCondition && marketCondition.trim().length > 0),
    hasTrendAnalysis: !!(trendAnalysis && trendAnalysis.trim().length > 0),
    hasRecommendation: !!(recommendation && recommendation.trim().length > 0),
    opportunitiesCount: opportunities.length,
    risksCount: risks.length,
    hasKeyLevels: !!(keyLevels && typeof keyLevels === 'object' && (keyLevels.support || keyLevels.resistance)),
    hasLLMAnalysis: hasLLMAnalysis,
    marketConditionPreview: marketCondition ? marketCondition.substring(0, 50) : '',
    recommendationPreview: recommendation ? recommendation.substring(0, 50) : ''
  });

  return (
    <div className="bg-black border border-gray-800 rounded-lg shadow p-6 mb-6">
      <div className="flex items-center gap-3 mb-4 flex-shrink-0">
        <h2 className="text-xl font-semibold text-white">{getTitle()}</h2>
        {recommendationRatio && (
          <span className={`px-3 py-1 rounded-full text-sm font-semibold ${
            symbol === ETFSymbols.KODEX_200
              ? 'bg-blue-900 border border-blue-700 text-blue-200'
              : 'bg-red-900 border border-red-700 text-red-200'
          }`}>
            {recommendationRatio}% 권장
          </span>
        )}
      </div>
      
      {/* LLM 분석 결과가 있는 경우 우선 표시 */}
      {hasLLMAnalysis ? (
        <div className="flex flex-col">
          {/* 상단 섹션들을 동일한 높이로 맞추기 위한 컨테이너 */}
          <div className="mb-6 flex flex-col gap-6 shrink-0">
            {/* 시장 상황 */}
            {marketCondition && (
              <div className="p-4 bg-gray-900 border border-gray-800 rounded-lg h-[280px] flex flex-col">
                <h3 className="text-lg font-semibold mb-3 text-white shrink-0">현재 시장 상황</h3>
                <div className="mb-4 flex-1 overflow-y-auto">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-3">
                    <div>
                      <p className="text-sm text-gray-400 mb-1">현재가</p>
                      <p className="text-xl font-bold text-blue-400">
                        {currentPrice.toLocaleString()}원
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-400 mb-1">트렌드</p>
                      <p className={`text-lg font-semibold ${
                        trend === 'UPTREND' ? 'text-green-400' :
                        trend === 'DOWNTREND' ? 'text-red-400' : 'text-gray-400'
                      }`}>
                        {trend === 'UPTREND' ? '상승' : trend === 'DOWNTREND' ? '하락' : '횡보'}
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-400 mb-1">RSI</p>
                      <p className={`text-lg font-semibold ${
                        rsi > 70 ? 'text-red-400' : rsi < 30 ? 'text-green-400' : 'text-gray-400'
                      }`}>
                        {rsi ? rsi.toFixed(2) : 'N/A'}
                        {rsi > 70 && ' (과매수)'}
                        {rsi < 30 && ' (과매도)'}
                      </p>
                    </div>
                    <div>
                      <p className="text-sm text-gray-400 mb-1">Order Blocks</p>
                      <p className="text-lg font-semibold">
                        <span className="text-green-400">{orderBlocks.filter(ob => ob.type === 'BULLISH').length}</span>
                        {' / '}
                        <span className="text-red-400">{orderBlocks.filter(ob => ob.type === 'BEARISH').length}</span>
                      </p>
                    </div>
                  </div>
                  <p className="text-gray-300 leading-relaxed whitespace-pre-line">{marketCondition}</p>
                </div>
              </div>
            )}

            {/* 추세 분석 */}
            {trendAnalysis && (
              <div className="p-4 bg-gray-900 border border-gray-800 rounded-lg h-[200px] flex flex-col">
                <h3 className="text-lg font-semibold mb-3 text-white shrink-0">추세 분석</h3>
                <div className="flex-1 overflow-y-auto">
                  <p className="text-gray-300 leading-relaxed whitespace-pre-line">{trendAnalysis}</p>
                </div>
              </div>
            )}

            {/* 주요 레벨 */}
            {(keyLevels.support || keyLevels.resistance) && (
              <div className="p-4 bg-gray-900 border border-gray-800 rounded-lg h-[220px] flex flex-col">
                <h3 className="text-lg font-semibold mb-3 text-white shrink-0">주요 레벨</h3>
                <div className="space-y-3 flex-1 overflow-y-auto">
                  {keyLevels.support && (
                    <div>
                      <h4 className="font-semibold text-green-400 mb-2">지지선</h4>
                      <p className="text-gray-300 leading-relaxed whitespace-pre-line">{keyLevels.support}</p>
                    </div>
                  )}
                  {keyLevels.resistance && (
                    <div>
                      <h4 className="font-semibold text-red-400 mb-2">저항선</h4>
                      <p className="text-gray-300 leading-relaxed whitespace-pre-line">{keyLevels.resistance}</p>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* 거래 기회 */}
          {opportunities.length > 0 && (
            <div className="mb-6">
              <h3 className="text-lg font-semibold mb-3 text-green-400">거래 기회</h3>
              <div className="space-y-3">
                {opportunities.map((opp, idx) => {
                  // opp가 객체인 경우와 문자열인 경우 모두 처리
                  const oppText = typeof opp === 'string' 
                    ? opp 
                    : opp.description || opp.strategy || JSON.stringify(opp);
                  const oppDetails = typeof opp === 'object' && opp !== null
                    ? {
                        entry_price: opp.entry_price,
                        target_price: opp.target_price,
                        stop_loss: opp.stop_loss,
                        risk_reward_ratio: opp.risk_reward_ratio
                      }
                    : null;
                  
                  return (
                    <div key={idx} className="p-4 border-l-4 border-green-500 bg-green-900 border-r border-t border-b border-green-700 rounded-r-lg">
                      <p className="text-gray-300 leading-relaxed whitespace-pre-line">{oppText}</p>
                      {oppDetails && (oppDetails.entry_price || oppDetails.target_price || oppDetails.stop_loss) && (
                        <div className="mt-3 pt-3 border-t border-green-700 grid grid-cols-2 md:grid-cols-4 gap-2 text-sm">
                          {oppDetails.entry_price && (
                            <div>
                              <span className="text-gray-400">진입가:</span>
                              <span className="font-semibold ml-1 text-white">{oppDetails.entry_price.toLocaleString()}원</span>
                            </div>
                          )}
                          {oppDetails.target_price && (
                            <div>
                              <span className="text-gray-400">목표가:</span>
                              <span className="font-semibold text-green-400 ml-1">{oppDetails.target_price.toLocaleString()}원</span>
                            </div>
                          )}
                          {oppDetails.stop_loss && (
                            <div>
                              <span className="text-gray-400">손절가:</span>
                              <span className="font-semibold text-red-400 ml-1">{oppDetails.stop_loss.toLocaleString()}원</span>
                            </div>
                          )}
                          {oppDetails.risk_reward_ratio && (
                            <div>
                              <span className="text-gray-400">R/R:</span>
                              <span className="font-semibold ml-1 text-white">1:{oppDetails.risk_reward_ratio}</span>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* 리스크 */}
          {risks.length > 0 && (
            <div className="mb-6">
              <h3 className="text-lg font-semibold mb-3 text-red-400">리스크</h3>
              <div className="space-y-3">
                {risks.map((risk, idx) => (
                  <div key={idx} className="p-4 border-l-4 border-red-500 bg-red-900 border-r border-t border-b border-red-700 rounded-r-lg">
                    <p className="text-gray-300 leading-relaxed whitespace-pre-line">{risk}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 종합 추천 */}
          {recommendation && (
            <div className="mb-6 p-4 bg-gray-900 border-2 border-yellow-600 rounded-lg">
              <h3 className="text-lg font-semibold mb-3 text-yellow-400">종합 추천</h3>
              <p className="text-gray-200 leading-relaxed whitespace-pre-line font-medium">{recommendation}</p>
            </div>
          )}

          {/* 주의사항 */}
          <div className="p-4 bg-blue-900 border border-blue-700 rounded-lg min-h-[180px] flex flex-col">
            <h4 className="font-semibold text-blue-300 mb-2">주의사항</h4>
            <ul className="list-disc list-inside text-sm text-blue-200 space-y-1 flex-1">
              <li>손절선은 반드시 설정하고, 리스크 관리 필수</li>
              <li>거래량과 함께 확인하여 신호의 강도를 판단</li>
              {trend === 'SIDEWAYS' && <li>현재 횡보 추세 중이므로 큰 움직임보다는 범위 거래 고려</li>}
              {rsi > 70 && <li>RSI 과매수 구간 - 단기 조정 가능성</li>}
              {rsi < 30 && <li>RSI 과매도 구간 - 반등 가능성</li>}
              {isInverse && <li>인버스 ETF는 일반 시장과 반대 방향으로 움직이므로 거래 전략 수립 시 이를 반드시 고려하세요</li>}
            </ul>
          </div>
        </div>
      ) : (
        /* LLM 분석 결과가 없는 경우 기본 정보만 표시 */
        <div className="p-4 bg-gray-900 border border-gray-800 rounded-lg">
          <h3 className="text-lg font-semibold mb-3 text-white">현재 시장 상황</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <p className="text-sm text-gray-400 mb-1">현재가</p>
              <p className="text-xl font-bold text-blue-400">
                {currentPrice.toLocaleString()}원
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-400 mb-1">트렌드</p>
              <p className={`text-lg font-semibold ${
                trend === 'UPTREND' ? 'text-green-400' :
                trend === 'DOWNTREND' ? 'text-red-400' : 'text-gray-400'
              }`}>
                {trend === 'UPTREND' ? '상승' : trend === 'DOWNTREND' ? '하락' : '횡보'}
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-400 mb-1">RSI</p>
              <p className={`text-lg font-semibold ${
                rsi > 70 ? 'text-red-400' : rsi < 30 ? 'text-green-400' : 'text-gray-400'
              }`}>
                {rsi ? rsi.toFixed(2) : 'N/A'}
                {rsi > 70 && ' (과매수)'}
                {rsi < 30 && ' (과매도)'}
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-400 mb-1">Order Blocks</p>
              <p className="text-lg font-semibold">
                <span className="text-green-400">{orderBlocks.filter(ob => ob.type === 'BULLISH').length}</span>
                {' / '}
                <span className="text-red-400">{orderBlocks.filter(ob => ob.type === 'BEARISH').length}</span>
              </p>
            </div>
          </div>
          <div className="mt-4 p-4 bg-yellow-900 border border-yellow-700 rounded-lg">
            <p className="text-yellow-300">LLM 분석 결과를 생성하는 중입니다. 잠시 후 다시 확인해주세요.</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default DailyAnalysisReport;
