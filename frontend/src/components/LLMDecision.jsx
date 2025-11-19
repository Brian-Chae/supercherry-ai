/**
 * LLM Decision 컴포넌트
 * LLM이 생성한 거래 결정을 시각적으로 표시합니다.
 */
const LLMDecision = ({ decision, loading }) => {
  if (loading) {
    return (
      <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
        <div className="animate-pulse">
          <div className="h-6 bg-gray-800 rounded w-1/3 mb-4"></div>
          <div className="space-y-2">
            <div className="h-4 bg-gray-800 rounded"></div>
            <div className="h-4 bg-gray-800 rounded w-5/6"></div>
          </div>
        </div>
      </div>
    );
  }

  if (!decision) {
    return (
      <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
        <p className="text-gray-400">거래 결정 데이터가 없습니다.</p>
      </div>
    );
  }

  const getActionColor = (action) => {
    switch (action?.toUpperCase()) {
      case 'BUY':
        return 'bg-green-900 text-green-300 border-green-700';
      case 'SELL':
        return 'bg-red-900 text-red-300 border-red-700';
      case 'FLAT':
        return 'bg-gray-900 text-gray-300 border-gray-700';
      default:
        return 'bg-gray-900 text-gray-300 border-gray-700';
    }
  };

  const getActionLabel = (action) => {
    switch (action?.toUpperCase()) {
      case 'BUY':
        return '매수';
      case 'SELL':
        return '매도';
      case 'FLAT':
        return '관망';
      default:
        return action || 'N/A';
    }
  };

  const getConfidenceColor = (confidence) => {
    if (confidence >= 0.7) return 'text-green-400';
    if (confidence >= 0.4) return 'text-yellow-400';
    return 'text-red-400';
  };

  const confidencePercent = Math.round((decision.confidence || 0) * 100);

  return (
    <div className="bg-black border border-gray-800 rounded-lg shadow p-6">
      <h2 className="text-xl font-semibold mb-4 text-white">LLM 거래 결정</h2>
      
      {/* 결정 요약 */}
      <div className="mb-6">
        <div className="flex items-center gap-4 mb-4">
          <div className={`px-6 py-3 rounded-lg border-2 ${getActionColor(decision.action)}`}>
            <div className="text-sm mb-1">결정</div>
            <div className="text-2xl font-bold">{getActionLabel(decision.action)}</div>
          </div>
          <div className="flex-1">
            <div className="text-sm text-gray-400 mb-1">신뢰도</div>
            <div className="flex items-center gap-2">
              <div className="flex-1 bg-gray-800 rounded-full h-4">
                <div
                  className={`h-4 rounded-full ${
                    confidencePercent >= 70
                      ? 'bg-green-500'
                      : confidencePercent >= 40
                      ? 'bg-yellow-500'
                      : 'bg-red-500'
                  }`}
                  style={{ width: `${confidencePercent}%` }}
                ></div>
              </div>
              <span className={`text-lg font-semibold ${getConfidenceColor(decision.confidence)}`}>
                {confidencePercent}%
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* 판단 근거 */}
      {decision.reasoning && (
        <div className="border-t border-gray-800 pt-4 mb-6">
          <h3 className="text-md font-semibold mb-2 text-white">판단 근거</h3>
          <p className="text-sm text-gray-300 whitespace-pre-wrap bg-gray-900 border border-gray-800 p-4 rounded">
            {decision.reasoning}
          </p>
        </div>
      )}

      {/* 가격 정보 */}
      {(decision.entry_price || decision.stop_loss || decision.take_profit) && (
        <div className="border-t border-gray-800 pt-4 mb-6">
          <h3 className="text-md font-semibold mb-3 text-white">가격 정보</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {decision.entry_price && (
              <div className="bg-blue-900 border border-blue-700 p-3 rounded">
                <div className="text-sm text-gray-400 mb-1">진입가</div>
                <div className="text-lg font-semibold text-blue-300">
                  {decision.entry_price.toLocaleString()}원
                </div>
              </div>
            )}
            {decision.stop_loss && (
              <div className="bg-red-900 border border-red-700 p-3 rounded">
                <div className="text-sm text-gray-400 mb-1">손절가</div>
                <div className="text-lg font-semibold text-red-300">
                  {decision.stop_loss.toLocaleString()}원
                </div>
              </div>
            )}
            {decision.take_profit && (
              <div className="bg-green-900 border border-green-700 p-3 rounded">
                <div className="text-sm text-gray-400 mb-1">익절가</div>
                <div className="text-lg font-semibold text-green-300">
                  {decision.take_profit.toLocaleString()}원
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* 포지션 정보 */}
      {(decision.position_size_percent !== null || decision.risk_reward_ratio !== null) && (
        <div className="border-t border-gray-800 pt-4 mb-6">
          <h3 className="text-md font-semibold mb-3 text-white">포지션 정보</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {decision.position_size_percent !== null && (
              <div className="bg-gray-900 border border-gray-800 p-3 rounded">
                <div className="text-sm text-gray-400 mb-1">포지션 크기</div>
                <div className="text-lg font-semibold text-white">{decision.position_size_percent}%</div>
              </div>
            )}
            {decision.risk_reward_ratio !== null && (
              <div className="bg-gray-900 border border-gray-800 p-3 rounded">
                <div className="text-sm text-gray-400 mb-1">Risk:Reward 비율</div>
                <div className="text-lg font-semibold text-white">1:{decision.risk_reward_ratio?.toFixed(2)}</div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* 주요 고려사항 */}
      {decision.key_factors && decision.key_factors.length > 0 && (
        <div className="border-t border-gray-800 pt-4 mb-6">
          <h3 className="text-md font-semibold mb-2 text-white">주요 고려사항</h3>
          <ul className="space-y-2">
            {decision.key_factors.map((factor, idx) => (
              <li key={idx} className="flex items-start gap-2 text-sm text-gray-300">
                <span className="text-blue-400 mt-1">•</span>
                <span>{factor}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* 주의사항 */}
      {decision.warnings && decision.warnings.length > 0 && (
        <div className="border-t border-gray-800 pt-4">
          <h3 className="text-md font-semibold mb-2 text-red-400">⚠️ 주의사항</h3>
          <ul className="space-y-2">
            {decision.warnings.map((warning, idx) => (
              <li key={idx} className="flex items-start gap-2 text-sm text-red-300">
                <span className="text-red-400 mt-1">⚠</span>
                <span>{warning}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};

export default LLMDecision;

