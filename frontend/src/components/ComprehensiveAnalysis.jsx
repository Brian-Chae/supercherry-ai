import React from 'react';
import { ETFSymbols } from '../constants';

const ComprehensiveAnalysis = ({ comprehensiveData }) => {
  if (!comprehensiveData || !comprehensiveData.comprehensive_analysis) {
    return (
      <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
        <p className="text-gray-400 text-center py-8">종합 분석 데이터가 없습니다.</p>
      </div>
    );
  }

  const { comprehensive_analysis, snapshot1, snapshot2 } = comprehensiveData;
  const { market_condition, allocation, recommendation, key_factors, risks } = comprehensive_analysis;

  const kodex200Ratio = allocation[ETFSymbols.KODEX_200] || allocation['069500'] || 50;
  const inverseRatio = allocation[ETFSymbols.KODEX_INVERSE] || allocation['114800'] || 50;

  return (
    <div className="bg-black border border-gray-800 rounded-lg shadow p-6 mb-6">
      <h2 className="text-xl font-semibold mb-4 text-white">종합 거래 전략</h2>
      
      {/* 시장 상황 */}
      <div className="mb-6 p-4 bg-gray-900 border border-gray-800 rounded-lg">
        <h3 className="text-lg font-semibold mb-3 text-white">시장 상황</h3>
        <p className={`text-2xl font-bold ${
          market_condition === '상승장' ? 'text-green-400' :
          market_condition === '하락장' ? 'text-red-400' : 'text-gray-400'
        }`}>
          {market_condition}
        </p>
      </div>

      {/* 권장 보유 비율 */}
      <div className="mb-6 p-4 bg-gray-900 border border-gray-800 rounded-lg">
        <h3 className="text-lg font-semibold mb-4 text-white">권장 ETF 보유 비율</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
          {/* KODEX 200 */}
          <div className="p-4 bg-black rounded-lg border-2 border-blue-600">
            <div className="flex items-center justify-between mb-2">
              <h4 className="font-semibold text-blue-300">KODEX 200</h4>
              <span className="text-2xl font-bold text-blue-400">{kodex200Ratio}%</span>
            </div>
            <div className="w-full bg-gray-800 rounded-full h-4 mb-2">
              <div
                className="bg-blue-500 h-4 rounded-full transition-all"
                style={{ width: `${kodex200Ratio}%` }}
              />
            </div>
            <div className="text-sm text-gray-300">
              현재가: {snapshot1?.price?.toLocaleString() || 'N/A'}원
              {snapshot1?.trend && ` | 트렌드: ${snapshot1.trend === 'UPTREND' ? '상승' : snapshot1.trend === 'DOWNTREND' ? '하락' : '횡보'}`}
            </div>
          </div>

          {/* KODEX 인버스 */}
          <div className="p-4 bg-black rounded-lg border-2 border-red-600">
            <div className="flex items-center justify-between mb-2">
              <h4 className="font-semibold text-red-300">KODEX 인버스</h4>
              <span className="text-2xl font-bold text-red-400">{inverseRatio}%</span>
            </div>
            <div className="w-full bg-gray-800 rounded-full h-4 mb-2">
              <div
                className="bg-red-500 h-4 rounded-full transition-all"
                style={{ width: `${inverseRatio}%` }}
              />
            </div>
            <div className="text-sm text-gray-300">
              현재가: {snapshot2?.price?.toLocaleString() || 'N/A'}원
              {snapshot2?.trend && ` | 트렌드: ${snapshot2.trend === 'UPTREND' ? '상승' : snapshot2.trend === 'DOWNTREND' ? '하락' : '횡보'}`}
            </div>
          </div>
        </div>

        {/* 비율 조정 이유 */}
        <div className="mt-4 p-3 bg-blue-900 rounded border border-blue-700">
          <h5 className="font-semibold text-blue-300 mb-2">비율 조정 이유</h5>
          <p className="text-sm text-blue-200">{recommendation}</p>
        </div>
      </div>

      {/* 주요 요인 */}
      {key_factors && key_factors.length > 0 && (
        <div className="mb-6">
          <h3 className="text-lg font-semibold mb-3 text-white">주요 요인</h3>
          <ul className="space-y-2">
            {key_factors.map((factor, idx) => (
              <li key={idx} className="p-3 bg-gray-900 rounded border-l-4 border-blue-500">
                <p className="text-sm text-gray-300">{factor}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* 리스크 */}
      {risks && risks.length > 0 && (
        <div className="mb-6">
          <h3 className="text-lg font-semibold mb-3 text-red-400">⚠️ 리스크</h3>
          <ul className="space-y-2">
            {risks.map((risk, idx) => (
              <li key={idx} className="p-3 bg-red-900 rounded border-l-4 border-red-500">
                <p className="text-sm text-red-200">{risk}</p>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};

export default ComprehensiveAnalysis;

