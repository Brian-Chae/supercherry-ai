import React from 'react';
import DailyAnalysisReport from './DailyAnalysisReport';
import { ETFSymbols } from '../constants';

const ComprehensiveAnalysis = ({ comprehensiveData }) => {
  if (!comprehensiveData || !comprehensiveData.comprehensive_analysis) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <p className="text-gray-500 text-center py-8">종합 분석 데이터가 없습니다.</p>
      </div>
    );
  }

  const { comprehensive_analysis, snapshot1, snapshot2, analysis1, analysis2 } = comprehensiveData;
  const { market_condition, allocation, recommendation, key_factors, risks } = comprehensive_analysis;

  const kodex200Ratio = allocation[ETFSymbols.KODEX_200] || allocation['069500'] || 50;
  const inverseRatio = allocation[ETFSymbols.KODEX_INVERSE] || allocation['114800'] || 50;

  return (
    <div className="bg-white rounded-lg shadow p-6 mb-6">
      <h2 className="text-xl font-semibold mb-4">종합 거래 전략</h2>
      
      {/* 시장 상황 */}
      <div className="mb-6 p-4 bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg border border-blue-200">
        <h3 className="text-lg font-semibold mb-3">시장 상황</h3>
        <p className={`text-2xl font-bold ${
          market_condition === '상승장' ? 'text-green-600' :
          market_condition === '하락장' ? 'text-red-600' : 'text-gray-600'
        }`}>
          {market_condition}
        </p>
      </div>

      {/* 권장 보유 비율 */}
      <div className="mb-6 p-4 bg-gray-50 rounded-lg">
        <h3 className="text-lg font-semibold mb-4">권장 ETF 보유 비율</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          {/* KODEX 200 */}
          <div className="p-4 bg-white rounded-lg border-2 border-blue-300">
            <div className="flex items-center justify-between mb-2">
              <h4 className="font-semibold text-blue-800">KODEX 200</h4>
              <span className="text-2xl font-bold text-blue-600">{kodex200Ratio}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-4 mb-2">
              <div
                className="bg-blue-500 h-4 rounded-full transition-all"
                style={{ width: `${kodex200Ratio}%` }}
              />
            </div>
            <div className="text-sm text-gray-600">
              현재가: {snapshot1?.price?.toLocaleString() || 'N/A'}원
              {snapshot1?.trend && ` | 트렌드: ${snapshot1.trend === 'UPTREND' ? '상승' : snapshot1.trend === 'DOWNTREND' ? '하락' : '횡보'}`}
            </div>
          </div>

          {/* KODEX 인버스 */}
          <div className="p-4 bg-white rounded-lg border-2 border-red-300">
            <div className="flex items-center justify-between mb-2">
              <h4 className="font-semibold text-red-800">KODEX 인버스</h4>
              <span className="text-2xl font-bold text-red-600">{inverseRatio}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-4 mb-2">
              <div
                className="bg-red-500 h-4 rounded-full transition-all"
                style={{ width: `${inverseRatio}%` }}
              />
            </div>
            <div className="text-sm text-gray-600">
              현재가: {snapshot2?.price?.toLocaleString() || 'N/A'}원
              {snapshot2?.trend && ` | 트렌드: ${snapshot2.trend === 'UPTREND' ? '상승' : snapshot2.trend === 'DOWNTREND' ? '하락' : '횡보'}`}
            </div>
          </div>
        </div>

        {/* 비율 조정 이유 */}
        <div className="mt-4 p-3 bg-blue-50 rounded border border-blue-200">
          <h5 className="font-semibold text-blue-800 mb-2">비율 조정 이유</h5>
          <p className="text-sm text-blue-700">{recommendation}</p>
        </div>
      </div>

      {/* 주요 요인 */}
      {key_factors && key_factors.length > 0 && (
        <div className="mb-6">
          <h3 className="text-lg font-semibold mb-3">주요 요인</h3>
          <ul className="space-y-2">
            {key_factors.map((factor, idx) => (
              <li key={idx} className="p-3 bg-gray-50 rounded border-l-4 border-blue-500">
                <p className="text-sm text-gray-700">{factor}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* 리스크 */}
      {risks && risks.length > 0 && (
        <div className="mb-6">
          <h3 className="text-lg font-semibold mb-3 text-red-600">⚠️ 리스크</h3>
          <ul className="space-y-2">
            {risks.map((risk, idx) => (
              <li key={idx} className="p-3 bg-red-50 rounded border-l-4 border-red-500">
                <p className="text-sm text-red-700">{risk}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* 개별 ETF 일일 거래 전략 분석 */}
      <div className="mt-8 border-t-2 border-gray-300 pt-6">
        <h3 className="text-xl font-semibold mb-6">개별 ETF 일일 거래 전략 분석</h3>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* KODEX 200 일일 거래 전략 분석 */}
          <div className="relative">
            {snapshot1 && analysis1 && (
              <DailyAnalysisReport 
                analysis={analysis1}
                snapshot={snapshot1}
                symbol={ETFSymbols.KODEX_200}
              />
            )}
            {snapshot1 && analysis1 && (
              <div className="absolute top-4 right-4">
                <span className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm font-semibold shadow-md">
                  {kodex200Ratio}% 권장
                </span>
              </div>
            )}
          </div>

          {/* KODEX 인버스 일일 거래 전략 분석 */}
          <div className="relative">
            {snapshot2 && analysis2 && (
              <DailyAnalysisReport 
                analysis={analysis2}
                snapshot={snapshot2}
                symbol={ETFSymbols.KODEX_INVERSE}
              />
            )}
            {snapshot2 && analysis2 && (
              <div className="absolute top-4 right-4">
                <span className="px-3 py-1 bg-red-100 text-red-800 rounded-full text-sm font-semibold shadow-md">
                  {inverseRatio}% 권장
                </span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ComprehensiveAnalysis;

