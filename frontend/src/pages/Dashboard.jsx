import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { balanceService } from "../services/balance";
import { llmService } from "../services/llm";
import { tradingAccountService } from "../services/tradingAccount";

const Dashboard = () => {
  const [tradingAccounts, setTradingAccounts] = useState([]);
  const [totalAssets, setTotalAssets] = useState(0);
  const [profitLoss, setProfitLoss] = useState(0);
  const [holdingCount, setHoldingCount] = useState(0);
  const [recentDecisions, setRecentDecisions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    setLoading(true);
    try {
      // 병렬로 데이터 로드
      const [accounts, decisions] = await Promise.all([
        tradingAccountService.getTradingAccounts(),
        llmService.getDecisionHistory({ limit: 5 }).catch(() => []), // 실패해도 계속 진행
      ]);

      setTradingAccounts(accounts);
      setRecentDecisions(decisions || []);

      // 모든 계정의 잔고 합산
      let totalValue = 0;
      let totalProfitLoss = 0;
      let totalHoldings = 0;

      for (const account of accounts.filter((acc) => acc.is_active)) {
        try {
          const balances = await balanceService.getBalance(account.id);
          totalHoldings += balances.length;
          balances.forEach((balance) => {
            if (balance.total_value) totalValue += balance.total_value;
            if (balance.profit_loss) totalProfitLoss += balance.profit_loss;
          });
        } catch (error) {
          console.error(
            `Failed to load balance for account ${account.id}:`,
            error
          );
        }
      }

      setTotalAssets(totalValue);
      setProfitLoss(totalProfitLoss);
      setHoldingCount(totalHoldings);
    } catch (error) {
      console.error("Failed to load dashboard data:", error);
    } finally {
      setLoading(false);
    }
  };

  const profitRate =
    totalAssets > 0 ? (profitLoss / (totalAssets - profitLoss)) * 100 : 0;

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">대시보드</h1>
        <button
          onClick={loadDashboardData}
          disabled={loading}
          className="px-4 py-2 bg-gray-500 text-white rounded-md hover:bg-gray-600 disabled:bg-gray-400"
        >
          {loading ? "새로고침 중..." : "새로고침"}
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
        <div className="bg-white p-6 rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-2">총 자산</h3>
          <p className="text-3xl font-bold text-blue-600">
            {loading ? "..." : totalAssets.toLocaleString() + "원"}
          </p>
        </div>
        <div className="bg-white p-6 rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-2">손익</h3>
          <p
            className={`text-3xl font-bold ${
              profitLoss >= 0 ? "text-red-600" : "text-blue-600"
            }`}
          >
            {loading
              ? "..."
              : (profitLoss >= 0 ? "+" : "") +
                profitLoss.toLocaleString() +
                "원"}
          </p>
          <p
            className={`text-sm mt-2 ${
              profitRate >= 0 ? "text-red-600" : "text-blue-600"
            }`}
          >
            {loading
              ? ""
              : (profitRate >= 0 ? "+" : "") + profitRate.toFixed(2) + "%"}
          </p>
        </div>
        <div className="bg-white p-6 rounded-lg shadow">
          <h3 className="text-lg font-semibold mb-2">보유 종목</h3>
          <p className="text-3xl font-bold">{loading ? "..." : holdingCount}</p>
        </div>
      </div>

      {/* 최근 LLM 판단 */}
      {recentDecisions.length > 0 && (
        <div className="bg-white p-6 rounded-lg shadow mb-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold">최근 판단</h2>
            <Link
              to="/decisions"
              className="text-sm text-blue-600 hover:text-blue-800"
            >
              전체 보기 →
            </Link>
          </div>
          <div className="space-y-3">
            {recentDecisions.map((decision) => {
              const getActionColor = (action) => {
                switch (action?.toUpperCase()) {
                  case "BUY":
                    return "bg-green-100 text-green-800";
                  case "SELL":
                    return "bg-red-100 text-red-800";
                  case "FLAT":
                    return "bg-gray-100 text-gray-800";
                  default:
                    return "bg-gray-100 text-gray-800";
                }
              };

              const getActionLabel = (action) => {
                switch (action?.toUpperCase()) {
                  case "BUY":
                    return "매수";
                  case "SELL":
                    return "매도";
                  case "FLAT":
                    return "관망";
                  default:
                    return action || "N/A";
                }
              };

              return (
                <div
                  key={decision.id}
                  className="p-4 bg-gray-50 rounded-md hover:bg-gray-100 transition-colors"
                >
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-3">
                      <span
                        className={`px-2 py-1 rounded text-xs font-semibold ${getActionColor(
                          decision.action
                        )}`}
                      >
                        {getActionLabel(decision.action)}
                      </span>
                      <span className="text-sm font-medium">
                        {decision.symbol_id}
                      </span>
                      <span className="text-xs text-gray-500">
                        {decision.timeframe}
                      </span>
                      <span className="text-xs text-gray-500">
                        신뢰도: {Math.round(decision.confidence * 100)}%
                      </span>
                    </div>
                    <span className="text-xs text-gray-500">
                      {new Date(decision.created_at).toLocaleString("ko-KR", {
                        month: "2-digit",
                        day: "2-digit",
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </span>
                  </div>
                  {decision.reasoning && (
                    <p className="text-sm text-gray-700 line-clamp-1">
                      {decision.reasoning}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* 거래 계정 목록 */}
      <div className="bg-white p-6 rounded-lg shadow">
        <h2 className="text-xl font-semibold mb-4">거래 계정</h2>
        {tradingAccounts.length > 0 ? (
          <div className="space-y-2">
            {tradingAccounts.map((account) => (
              <div
                key={account.id}
                className="p-3 bg-gray-50 rounded-md flex justify-between items-center"
              >
                <div>
                  <span className="font-medium">{account.account_number}</span>
                  <span
                    className={`ml-2 text-sm ${
                      account.is_active ? "text-green-600" : "text-gray-500"
                    }`}
                  >
                    {account.is_active ? "(활성)" : "(비활성)"}
                  </span>
                </div>
                <span className="text-sm text-gray-500">
                  등록일: {new Date(account.created_at).toLocaleDateString()}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-gray-500">
            거래 계정이 없습니다. 설정에서 계정을 등록하세요.
          </p>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
