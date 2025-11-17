import { useState, useEffect } from 'react';
import { llmService } from '../services/llm';
import { Link } from 'react-router-dom';

const DecisionHistory = () => {
  const [decisions, setDecisions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({
    symbol: '',
    timeframe: '',
  });
  const [selectedDecision, setSelectedDecision] = useState(null);

  const timeframes = [
    { value: '', label: '전체' },
    { value: '1m', label: '1분' },
    { value: '5m', label: '5분' },
    { value: '15m', label: '15분' },
    { value: '1h', label: '1시간' },
    { value: '4h', label: '4시간' },
    { value: '1d', label: '일봉' },
    { value: '1w', label: '주봉' },
  ];

  const loadHistory = async () => {
    setLoading(true);
    try {
      const data = await llmService.getDecisionHistory({
        symbol: filters.symbol || undefined,
        timeframe: filters.timeframe || undefined,
        limit: 50,
      });
      setDecisions(data);
    } catch (error) {
      console.error('Failed to load decision history:', error);
      alert('히스토리 조회 실패: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  // 필터 변경 시 자동으로 다시 로드
  useEffect(() => {
    loadHistory();
  }, [filters.symbol, filters.timeframe]);

  const handleFilterChange = (key, value) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
  };

  const handleApplyFilters = () => {
    loadHistory();
  };

  const getActionColor = (action) => {
    switch (action?.toUpperCase()) {
      case 'BUY':
        return 'bg-green-100 text-green-800';
      case 'SELL':
        return 'bg-red-100 text-red-800';
      case 'FLAT':
        return 'bg-gray-100 text-gray-800';
      default:
        return 'bg-gray-100 text-gray-800';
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

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleString('ko-KR', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">LLM 판단 히스토리</h1>

      {/* 필터 */}
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              종목 코드
            </label>
            <input
              type="text"
              value={filters.symbol}
              onChange={(e) => handleFilterChange('symbol', e.target.value)}
              placeholder="예: 069500"
              className="w-full px-3 py-2 border border-gray-300 rounded-md"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              타임프레임
            </label>
            <select
              value={filters.timeframe}
              onChange={(e) => handleFilterChange('timeframe', e.target.value)}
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
              onClick={() => {
                setFilters({ symbol: '', timeframe: '' });
              }}
              className="px-4 py-2 bg-gray-500 text-white rounded-md hover:bg-gray-600"
            >
              초기화
            </button>
          </div>
        </div>
      </div>

      {/* 히스토리 목록 */}
      {loading ? (
        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-center py-8">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto"></div>
            <p className="mt-4 text-gray-600">로딩 중...</p>
          </div>
        </div>
      ) : decisions.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-6">
          <p className="text-gray-500 text-center py-8">판단 히스토리가 없습니다.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {decisions.map((decision) => (
            <div
              key={decision.id}
              className="bg-white rounded-lg shadow p-6 hover:shadow-lg transition-shadow cursor-pointer"
              onClick={() => setSelectedDecision(selectedDecision?.id === decision.id ? null : decision)}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-4 mb-3">
                    <span className={`px-3 py-1 rounded text-sm font-semibold ${getActionColor(decision.action)}`}>
                      {getActionLabel(decision.action)}
                    </span>
                    <span className="text-sm text-gray-500">
                      {decision.symbol_id} / {decision.timeframe}
                    </span>
                    <span className="text-sm text-gray-500">
                      신뢰도: {Math.round(decision.confidence * 100)}%
                    </span>
                    <span className="text-sm text-gray-500">
                      {formatDate(decision.created_at)}
                    </span>
                  </div>

                  {decision.reasoning && (
                    <p className="text-sm text-gray-700 line-clamp-2 mb-2">
                      {decision.reasoning}
                    </p>
                  )}

                  {/* 가격 정보 */}
                  {(decision.entry_price || decision.stop_loss || decision.take_profit) && (
                    <div className="flex gap-4 text-sm text-gray-600 mt-2">
                      {decision.entry_price && (
                        <span>진입: {decision.entry_price.toLocaleString()}원</span>
                      )}
                      {decision.stop_loss && (
                        <span className="text-red-600">
                          손절: {decision.stop_loss.toLocaleString()}원
                        </span>
                      )}
                      {decision.take_profit && (
                        <span className="text-green-600">
                          익절: {decision.take_profit.toLocaleString()}원
                        </span>
                      )}
                    </div>
                  )}
                </div>
              </div>

              {/* 상세 정보 (클릭 시 확장) */}
              {selectedDecision?.id === decision.id && (
                <div className="mt-4 pt-4 border-t space-y-3">
                  {decision.reasoning && (
                    <div>
                      <h4 className="text-sm font-semibold mb-2">판단 근거</h4>
                      <p className="text-sm text-gray-700 whitespace-pre-wrap bg-gray-50 p-3 rounded">
                        {decision.reasoning}
                      </p>
                    </div>
                  )}

                  {decision.key_factors && decision.key_factors.length > 0 && (
                    <div>
                      <h4 className="text-sm font-semibold mb-2">주요 고려사항</h4>
                      <ul className="space-y-1">
                        {decision.key_factors.map((factor, idx) => (
                          <li key={idx} className="text-sm text-gray-700 flex items-start gap-2">
                            <span className="text-blue-500">•</span>
                            <span>{factor}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {decision.warnings && decision.warnings.length > 0 && (
                    <div>
                      <h4 className="text-sm font-semibold mb-2 text-red-600">⚠️ 주의사항</h4>
                      <ul className="space-y-1">
                        {decision.warnings.map((warning, idx) => (
                          <li key={idx} className="text-sm text-red-700 flex items-start gap-2">
                            <span>⚠</span>
                            <span>{warning}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {decision.risk_reward_ratio && (
                    <div className="text-sm text-gray-600">
                      Risk:Reward 비율: 1:{decision.risk_reward_ratio.toFixed(2)}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default DecisionHistory;

