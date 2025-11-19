import React from 'react';
import { ETFSymbols } from '../constants';
import { logger } from '../utils/logger';

const DailyAnalysisReport = ({ analysis, snapshot, symbol }) => {
  if (!analysis || !snapshot) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <p className="text-gray-500 text-center py-8">분석 데이터가 없습니다.</p>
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
  
  const marketCondition = analysisObj?.market_condition || '';
  const trendAnalysis = analysisObj?.trend_analysis || '';
  const keyLevels = analysisObj?.key_levels || {};
  const opportunities = analysisObj?.opportunities || [];
  const risks = analysisObj?.risks || [];
  const recommendation = analysisObj?.recommendation || '';

  // LLM 분석 결과가 있는지 확인
  const hasLLMAnalysis = marketCondition || trendAnalysis || recommendation;
  
  // 디버깅 로그
  logger.log('[DailyAnalysisReport] 분석 데이터 확인:', {
    hasAnalysis: !!analysis,
    analysisType: typeof analysis,
    hasMarketCondition: !!marketCondition,
    hasTrendAnalysis: !!trendAnalysis,
    hasRecommendation: !!recommendation,
    opportunitiesCount: opportunities.length,
    risksCount: risks.length
  });

  return (
    <div className="bg-white rounded-lg shadow p-6 mb-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold">일일 거래 전략 분석</h2>
        {isInverse && (
          <span className="px-3 py-1 bg-red-100 text-red-800 rounded-full text-sm font-semibold">
            인버스 ETF
          </span>
        )}
      </div>
      
      {/* LLM 분석 결과가 있는 경우 우선 표시 */}
      {hasLLMAnalysis ? (
        <>
          {/* 시장 상황 */}
          {marketCondition && (
            <div className="mb-6 p-4 bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg border border-blue-200">
              <h3 className="text-lg font-semibold mb-3">현재 시장 상황</h3>
              <div className="mb-4">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-3">
                  <div>
                    <p className="text-sm text-gray-500 mb-1">현재가</p>
                    <p className="text-xl font-bold text-blue-600">
                      {currentPrice.toLocaleString()}원
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500 mb-1">트렌드</p>
                    <p className={`text-lg font-semibold ${
                      trend === 'UPTREND' ? 'text-green-600' :
                      trend === 'DOWNTREND' ? 'text-red-600' : 'text-gray-600'
                    }`}>
                      {trend === 'UPTREND' ? '상승' : trend === 'DOWNTREND' ? '하락' : '횡보'}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500 mb-1">RSI</p>
                    <p className={`text-lg font-semibold ${
                      rsi > 70 ? 'text-red-600' : rsi < 30 ? 'text-green-600' : 'text-gray-600'
                    }`}>
                      {rsi ? rsi.toFixed(2) : 'N/A'}
                      {rsi > 70 && ' (과매수)'}
                      {rsi < 30 && ' (과매도)'}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-500 mb-1">Order Blocks</p>
                    <p className="text-lg font-semibold">
                      <span className="text-green-600">{orderBlocks.filter(ob => ob.type === 'BULLISH').length}</span>
                      {' / '}
                      <span className="text-red-600">{orderBlocks.filter(ob => ob.type === 'BEARISH').length}</span>
                    </p>
                  </div>
                </div>
                <p className="text-gray-700 leading-relaxed whitespace-pre-line">{marketCondition}</p>
              </div>
            </div>
          )}

          {/* 추세 분석 */}
          {trendAnalysis && (
            <div className="mb-6 p-4 bg-gray-50 rounded-lg border border-gray-200">
              <h3 className="text-lg font-semibold mb-3">추세 분석</h3>
              <p className="text-gray-700 leading-relaxed whitespace-pre-line">{trendAnalysis}</p>
            </div>
          )}

          {/* 주요 레벨 */}
          {(keyLevels.support || keyLevels.resistance) && (
            <div className="mb-6 p-4 bg-green-50 rounded-lg border border-green-200">
              <h3 className="text-lg font-semibold mb-3">주요 레벨</h3>
              <div className="space-y-3">
                {keyLevels.support && (
                  <div>
                    <h4 className="font-semibold text-green-800 mb-2">지지선</h4>
                    <p className="text-gray-700 leading-relaxed whitespace-pre-line">{keyLevels.support}</p>
                  </div>
                )}
                {keyLevels.resistance && (
                  <div>
                    <h4 className="font-semibold text-red-800 mb-2">저항선</h4>
                    <p className="text-gray-700 leading-relaxed whitespace-pre-line">{keyLevels.resistance}</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* 거래 기회 */}
          {opportunities.length > 0 && (
            <div className="mb-6">
              <h3 className="text-lg font-semibold mb-3 text-green-600">거래 기회</h3>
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
                    <div key={idx} className="p-4 border-l-4 border-green-500 bg-green-50 rounded-r-lg">
                      <p className="text-gray-700 leading-relaxed whitespace-pre-line">{oppText}</p>
                      {oppDetails && (oppDetails.entry_price || oppDetails.target_price || oppDetails.stop_loss) && (
                        <div className="mt-3 pt-3 border-t border-green-200 grid grid-cols-2 md:grid-cols-4 gap-2 text-sm">
                          {oppDetails.entry_price && (
                            <div>
                              <span className="text-gray-600">진입가:</span>
                              <span className="font-semibold ml-1">{oppDetails.entry_price.toLocaleString()}원</span>
                            </div>
                          )}
                          {oppDetails.target_price && (
                            <div>
                              <span className="text-gray-600">목표가:</span>
                              <span className="font-semibold text-green-600 ml-1">{oppDetails.target_price.toLocaleString()}원</span>
                            </div>
                          )}
                          {oppDetails.stop_loss && (
                            <div>
                              <span className="text-gray-600">손절가:</span>
                              <span className="font-semibold text-red-600 ml-1">{oppDetails.stop_loss.toLocaleString()}원</span>
                            </div>
                          )}
                          {oppDetails.risk_reward_ratio && (
                            <div>
                              <span className="text-gray-600">R/R:</span>
                              <span className="font-semibold ml-1">1:{oppDetails.risk_reward_ratio}</span>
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
              <h3 className="text-lg font-semibold mb-3 text-red-600">리스크</h3>
              <div className="space-y-3">
                {risks.map((risk, idx) => (
                  <div key={idx} className="p-4 border-l-4 border-red-500 bg-red-50 rounded-r-lg">
                    <p className="text-gray-700 leading-relaxed whitespace-pre-line">{risk}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 종합 추천 */}
          {recommendation && (
            <div className="mb-6 p-4 bg-gradient-to-r from-yellow-50 to-orange-50 rounded-lg border-2 border-yellow-300">
              <h3 className="text-lg font-semibold mb-3 text-orange-800">종합 추천</h3>
              <p className="text-gray-800 leading-relaxed whitespace-pre-line font-medium">{recommendation}</p>
            </div>
          )}
        </>
      ) : (
        /* LLM 분석 결과가 없는 경우 기본 정보만 표시 */
        <div className="mb-6 p-4 bg-gray-50 rounded-lg">
          <h3 className="text-lg font-semibold mb-3">현재 시장 상황</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <p className="text-sm text-gray-500 mb-1">현재가</p>
              <p className="text-xl font-bold text-blue-600">
                {currentPrice.toLocaleString()}원
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-500 mb-1">트렌드</p>
              <p className={`text-lg font-semibold ${
                trend === 'UPTREND' ? 'text-green-600' :
                trend === 'DOWNTREND' ? 'text-red-600' : 'text-gray-600'
              }`}>
                {trend === 'UPTREND' ? '상승' : trend === 'DOWNTREND' ? '하락' : '횡보'}
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-500 mb-1">RSI</p>
              <p className={`text-lg font-semibold ${
                rsi > 70 ? 'text-red-600' : rsi < 30 ? 'text-green-600' : 'text-gray-600'
              }`}>
                {rsi ? rsi.toFixed(2) : 'N/A'}
                {rsi > 70 && ' (과매수)'}
                {rsi < 30 && ' (과매도)'}
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-500 mb-1">Order Blocks</p>
              <p className="text-lg font-semibold">
                <span className="text-green-600">{orderBlocks.filter(ob => ob.type === 'BULLISH').length}</span>
                {' / '}
                <span className="text-red-600">{orderBlocks.filter(ob => ob.type === 'BEARISH').length}</span>
              </p>
            </div>
          </div>
          <div className="mt-4 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
            <p className="text-yellow-800">LLM 분석 결과를 생성하는 중입니다. 잠시 후 다시 확인해주세요.</p>
          </div>
        </div>
      )}

      {/* 주의사항 */}
      <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <h4 className="font-semibold text-blue-800 mb-2">주의사항</h4>
        <ul className="list-disc list-inside text-sm text-blue-700 space-y-1">
          <li>손절선은 반드시 설정하고, 리스크 관리 필수</li>
          <li>거래량과 함께 확인하여 신호의 강도를 판단</li>
          {trend === 'SIDEWAYS' && <li>현재 횡보 추세 중이므로 큰 움직임보다는 범위 거래 고려</li>}
          {rsi > 70 && <li>RSI 과매수 구간 - 단기 조정 가능성</li>}
          {rsi < 30 && <li>RSI 과매도 구간 - 반등 가능성</li>}
          {isInverse && <li>인버스 ETF는 일반 시장과 반대 방향으로 움직이므로 거래 전략 수립 시 이를 반드시 고려하세요</li>}
        </ul>
      </div>
    </div>
  );
};

export default DailyAnalysisReport;
