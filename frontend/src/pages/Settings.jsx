import { useState, useEffect } from 'react';
import api from '../services/api';
import { tradingAccountService } from '../services/tradingAccount';
import { handleApiError, logError } from '../utils/errorHandler';
import { logger } from '../utils/logger';

const Settings = () => {
  const [activeTab, setActiveTab] = useState('strategy');
  
  // 전략 설정 상태
  const [strategy, setStrategy] = useState({
    name: '',
    vwap_period: 1,
    entry_threshold: 0.5,
    exit_threshold: 1.0,
    stop_loss_percent: 2.0,
    take_profit_percent: 3.0,
    max_holding_days: 5,
  });

  // 거래 설정 상태
  const [trading, setTrading] = useState({
    default_order_method: 'MARKET',
    default_quantity: 1,
  });

  // 계정 설정 상태
  const [account, setAccount] = useState({
    account_number: '',
    app_key: '',
    app_secret: '',
  });
  const [tradingAccounts, setTradingAccounts] = useState([]);

  // Gemini 설정 상태
  const [gemini, setGemini] = useState({
    api_key: '',
    model: 'gemini-2.5-pro',
  });
  const [geminiSettings, setGeminiSettings] = useState(null);
  const [geminiLoading, setGeminiLoading] = useState(false);

  // 자동 배치 수집기 설정 상태
  const [dataCollection, setDataCollection] = useState({
    enabled: false,
  });
  const [dataCollectionSettings, setDataCollectionSettings] = useState(null);
  const [dataCollectionLoading, setDataCollectionLoading] = useState(false);
  const [dataCollectionSaving, setDataCollectionSaving] = useState(false);

  useEffect(() => {
    loadTradingAccounts();
    loadGeminiSettings();
    loadDataCollectionSettings();
  }, []);

  const loadTradingAccounts = async () => {
    try {
      const accounts = await tradingAccountService.getTradingAccounts();
      setTradingAccounts(accounts);
    } catch (error) {
      logError(error, 'Settings.loadTradingAccounts');
    }
  };

  const handleStrategySave = async () => {
    try {
      await api.post('/api/strategy', strategy);
      alert('전략이 저장되었습니다.');
    } catch (error) {
      logError(error, 'Settings');
      alert('저장 실패: ' + handleApiError(error));
    }
  };

  const handleAccountSave = async () => {
    try {
      await tradingAccountService.createTradingAccount(account);
      alert('계정이 연결되었습니다.');
      setAccount({
        account_number: '',
        app_key: '',
        app_secret: '',
      });
      loadTradingAccounts(); // 계정 목록 새로고침
    } catch (error) {
      logError(error, 'Settings');
      alert('저장 실패: ' + handleApiError(error));
    }
  };

  const loadGeminiSettings = async () => {
    try {
      setGeminiLoading(true);
      const response = await api.get('/api/system/gemini-api-key');
      setGeminiSettings(response.data);
      // API Key는 보안상 반환되지 않으므로, 설정되어 있으면 빈 문자열로 유지
      if (response.data.api_key_set) {
        setGemini({
          ...gemini,
          model: response.data.model || 'gemini-2.5-pro',
        });
      }
    } catch (error) {
      logError(error, 'Settings.loadGeminiSettings');
    } finally {
      setGeminiLoading(false);
    }
  };

  const handleGeminiSave = async () => {
    if (!gemini.api_key.trim()) {
      alert('API Key를 입력해주세요.');
      return;
    }

    try {
      await api.put('/api/system/gemini-api-key', {
        api_key: gemini.api_key,
        model: gemini.model,
      });
      alert('Gemini 설정이 저장되었습니다.');
      setGemini({
        api_key: '', // 보안상 저장 후 초기화
        model: gemini.model,
      });
      loadGeminiSettings(); // 설정 새로고침
    } catch (error) {
      logError(error, 'Settings');
      alert('저장 실패: ' + handleApiError(error));
    }
  };

  const loadDataCollectionSettings = async () => {
    try {
      setDataCollectionLoading(true);
      const response = await api.get('/api/system/data-collection');
      setDataCollectionSettings(response.data);
      setDataCollection({
        enabled: response.data.enabled,
      });
    } catch (error) {
      logError(error, 'Settings.loadDataCollectionSettings');
    } finally {
      setDataCollectionLoading(false);
    }
  };

  const handleDataCollectionToggle = async () => {
    const newValue = !dataCollection.enabled;
    
    try {
      setDataCollectionSaving(true);
      const response = await api.put('/api/system/data-collection', {
        value: newValue,
      });
      
      setDataCollectionSettings(response.data);
      setDataCollection({
        enabled: response.data.enabled,
      });
      
      alert(
        newValue 
          ? '자동 배치 수집기가 시작되었습니다.' 
          : '자동 배치 수집기가 중지되었습니다.'
      );
    } catch (error) {
      logError(error, 'Settings');
      alert('설정 변경 실패: ' + handleApiError(error));
      // 실패 시 원래 값으로 복구
      loadDataCollectionSettings();
    } finally {
      setDataCollectionSaving(false);
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">설정</h1>
      
      <div className="bg-white rounded-lg shadow">
        {/* 탭 메뉴 */}
        <div className="border-b border-gray-200">
          <nav className="flex">
            <button
              onClick={() => setActiveTab('strategy')}
              className={`px-6 py-3 font-medium ${
                activeTab === 'strategy'
                  ? 'border-b-2 border-blue-500 text-blue-600'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              전략 설정
            </button>
            <button
              onClick={() => setActiveTab('trading')}
              className={`px-6 py-3 font-medium ${
                activeTab === 'trading'
                  ? 'border-b-2 border-blue-500 text-blue-600'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              거래 설정
            </button>
            <button
              onClick={() => setActiveTab('account')}
              className={`px-6 py-3 font-medium ${
                activeTab === 'account'
                  ? 'border-b-2 border-blue-500 text-blue-600'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              계정 설정
            </button>
            <button
              onClick={() => setActiveTab('gemini')}
              className={`px-6 py-3 font-medium ${
                activeTab === 'gemini'
                  ? 'border-b-2 border-blue-500 text-blue-600'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              Gemini 설정
            </button>
            <button
              onClick={() => setActiveTab('data-collection')}
              className={`px-6 py-3 font-medium ${
                activeTab === 'data-collection'
                  ? 'border-b-2 border-blue-500 text-blue-600'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              데이터 수집
            </button>
          </nav>
        </div>

        {/* 탭 내용 */}
        <div className="p-6">
          {activeTab === 'strategy' && (
            <div className="space-y-4">
              <h2 className="text-lg font-semibold mb-4">VWAP 전략 설정</h2>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">전략 이름</label>
                <input
                  type="text"
                  value={strategy.name}
                  onChange={(e) => setStrategy({ ...strategy, name: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">VWAP 기간 (일)</label>
                  <input
                    type="number"
                    value={strategy.vwap_period}
                    onChange={(e) => setStrategy({ ...strategy, vwap_period: parseInt(e.target.value) })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">진입 임계값 (%)</label>
                  <input
                    type="number"
                    step="0.1"
                    value={strategy.entry_threshold}
                    onChange={(e) => setStrategy({ ...strategy, entry_threshold: parseFloat(e.target.value) })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">청산 임계값 (%)</label>
                  <input
                    type="number"
                    step="0.1"
                    value={strategy.exit_threshold}
                    onChange={(e) => setStrategy({ ...strategy, exit_threshold: parseFloat(e.target.value) })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">손절매 비율 (%)</label>
                  <input
                    type="number"
                    step="0.1"
                    value={strategy.stop_loss_percent}
                    onChange={(e) => setStrategy({ ...strategy, stop_loss_percent: parseFloat(e.target.value) })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">익절매 비율 (%)</label>
                  <input
                    type="number"
                    step="0.1"
                    value={strategy.take_profit_percent}
                    onChange={(e) => setStrategy({ ...strategy, take_profit_percent: parseFloat(e.target.value) })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">최대 보유 기간 (일)</label>
                  <input
                    type="number"
                    value={strategy.max_holding_days}
                    onChange={(e) => setStrategy({ ...strategy, max_holding_days: parseInt(e.target.value) })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md"
                  />
                </div>
              </div>

              <button
                onClick={handleStrategySave}
                className="px-6 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600"
              >
                저장
              </button>
            </div>
          )}

          {activeTab === 'trading' && (
            <div className="space-y-4">
              <h2 className="text-lg font-semibold mb-4">거래 설정</h2>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">기본 주문 방법</label>
                <select
                  value={trading.default_order_method}
                  onChange={(e) => setTrading({ ...trading, default_order_method: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md"
                >
                  <option value="MARKET">시장가</option>
                  <option value="LIMIT">지정가</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">기본 수량</label>
                <input
                  type="number"
                  value={trading.default_quantity}
                  onChange={(e) => setTrading({ ...trading, default_quantity: parseInt(e.target.value) })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md"
                />
              </div>
            </div>
          )}

          {activeTab === 'account' && (
            <div className="space-y-4">
              <h2 className="text-lg font-semibold mb-4">한국투자증권 계정 연결</h2>
              
              {/* 등록된 계정 목록 */}
              {tradingAccounts.length > 0 && (
                <div className="mb-6">
                  <h3 className="text-md font-medium mb-2">등록된 계정</h3>
                  <div className="space-y-2">
                    {tradingAccounts.map((acc) => (
                      <div key={acc.id} className="p-3 bg-gray-50 rounded-md flex justify-between items-center">
                        <div>
                          <span className="font-medium">{acc.account_number}</span>
                          <span className={`ml-2 text-sm ${acc.is_active ? 'text-green-600' : 'text-gray-500'}`}>
                            {acc.is_active ? '(활성)' : '(비활성)'}
                          </span>
                        </div>
                        <span className="text-sm text-gray-500">
                          {new Date(acc.created_at).toLocaleDateString()}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="border-t pt-4">
                <h3 className="text-md font-medium mb-4">새 계정 추가</h3>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">계좌번호</label>
                  <input
                    type="text"
                    value={account.account_number}
                    onChange={(e) => setAccount({ ...account, account_number: e.target.value })}
                    placeholder="예: 12345678-01"
                    className="w-full px-3 py-2 border border-gray-300 rounded-md"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">APP_KEY</label>
                  <input
                    type="text"
                    value={account.app_key}
                    onChange={(e) => setAccount({ ...account, app_key: e.target.value })}
                    placeholder="한국투자증권 API App Key"
                    className="w-full px-3 py-2 border border-gray-300 rounded-md"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">APP_SECRET</label>
                  <input
                    type="password"
                    value={account.app_secret}
                    onChange={(e) => setAccount({ ...account, app_secret: e.target.value })}
                    placeholder="한국투자증권 API App Secret"
                    className="w-full px-3 py-2 border border-gray-300 rounded-md"
                  />
                </div>

                <button
                  onClick={handleAccountSave}
                  disabled={!account.account_number || !account.app_key || !account.app_secret}
                  className="mt-4 px-6 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 disabled:bg-gray-400 disabled:cursor-not-allowed"
                >
                  계정 추가
                </button>
              </div>
            </div>
          )}

          {activeTab === 'gemini' && (
            <div className="space-y-4">
              <h2 className="text-lg font-semibold mb-4">Google Gemini API 설정</h2>
              
              {geminiLoading ? (
                <div className="text-center py-8 text-gray-500">로딩 중...</div>
              ) : (
                <>
                  {/* 현재 설정 상태 */}
                  {geminiSettings && (
                    <div className="mb-6 p-4 bg-gray-50 rounded-md">
                      <h3 className="text-md font-medium mb-2">현재 설정</h3>
                      <div className="space-y-2 text-sm">
                        <div className="flex justify-between">
                          <span className="text-gray-600">API Key 상태:</span>
                          <span className={geminiSettings.api_key_set ? 'text-green-600 font-medium' : 'text-red-600'}>
                            {geminiSettings.api_key_set ? '✅ 설정됨' : '❌ 미설정'}
                          </span>
                        </div>
                        {geminiSettings.key_preview && (
                          <div className="flex justify-between">
                            <span className="text-gray-600">Key 미리보기:</span>
                            <span className="font-mono text-gray-700">{geminiSettings.key_preview}</span>
                          </div>
                        )}
                        <div className="flex justify-between">
                          <span className="text-gray-600">모델:</span>
                          <span className="font-medium">{geminiSettings.model}</span>
                        </div>
                      </div>
                    </div>
                  )}

                  <div className="border-t pt-4">
                    <h3 className="text-md font-medium mb-4">설정 변경</h3>
                    
                    <div className="mb-4">
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Gemini API Key
                      </label>
                      <input
                        type="password"
                        value={gemini.api_key}
                        onChange={(e) => setGemini({ ...gemini, api_key: e.target.value })}
                        placeholder={geminiSettings?.api_key_set ? '새로운 API Key를 입력하세요' : 'AIzaSy...'}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md"
                      />
                      <p className="mt-1 text-xs text-gray-500">
                        {geminiSettings?.api_key_set 
                          ? '새로운 Key를 입력하면 기존 Key가 교체됩니다.'
                          : 'Google AI Studio에서 발급받은 API Key를 입력하세요.'}
                      </p>
                    </div>

                    <div className="mb-4">
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        모델 선택
                      </label>
                      <select
                        value={gemini.model}
                        onChange={(e) => setGemini({ ...gemini, model: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md"
                      >
                        <option value="gemini-2.5-pro">Gemini 2.5 Pro (권장, 최신)</option>
                        <option value="gemini-2.5-flash">Gemini 2.5 Flash (빠름)</option>
                        <option value="gemini-pro-latest">Gemini Pro Latest (레거시 호환)</option>
                        <option value="gemini-flash-latest">Gemini Flash Latest (레거시 호환)</option>
                      </select>
                      <p className="mt-1 text-xs text-gray-500">
                        Gemini 2.5 Pro는 더 정확하고 긴 컨텍스트를 지원하며, Flash는 더 빠르고 비용 효율적입니다.
                      </p>
                    </div>

                    <button
                      onClick={handleGeminiSave}
                      disabled={!gemini.api_key.trim()}
                      className="px-6 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 disabled:bg-gray-400 disabled:cursor-not-allowed"
                    >
                      저장
                    </button>
                  </div>
                </>
              )}
            </div>
          )}

          {activeTab === 'data-collection' && (
            <div className="space-y-4">
              <h2 className="text-lg font-semibold mb-4">자동 배치 데이터 수집 설정</h2>
              
              {dataCollectionLoading ? (
                <div className="text-center py-8 text-gray-500">로딩 중...</div>
              ) : (
                <>
                  {/* 현재 설정 상태 */}
                  {dataCollectionSettings && (
                    <div className="mb-6 p-4 bg-gray-50 rounded-md">
                      <h3 className="text-md font-medium mb-2">현재 상태</h3>
                      <div className="space-y-2 text-sm">
                        <div className="flex justify-between">
                          <span className="text-gray-600">수집 활성화:</span>
                          <span className={dataCollectionSettings.enabled ? 'text-green-600 font-medium' : 'text-gray-600'}>
                            {dataCollectionSettings.enabled ? '✅ 활성화' : '❌ 비활성화'}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-600">실행 상태:</span>
                          <span className={
                            dataCollectionSettings.status === 'running' 
                              ? 'text-green-600 font-medium' 
                              : dataCollectionSettings.status === 'stopped'
                              ? 'text-gray-600'
                              : 'text-red-600'
                          }>
                            {dataCollectionSettings.status === 'running' 
                              ? '🟢 실행 중' 
                              : dataCollectionSettings.status === 'stopped'
                              ? '⚪ 중지됨'
                              : '🔴 오류'}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-600">등록된 작업 수:</span>
                          <span className="font-medium">{dataCollectionSettings.registered_jobs}개</span>
                        </div>
                      </div>
                    </div>
                  )}

                  <div className="border-t pt-4">
                    <h3 className="text-md font-medium mb-4">설정 변경</h3>
                    
                    <div className="mb-4">
                      <div className="flex items-center justify-between p-4 bg-white border border-gray-300 rounded-md">
                        <div>
                          <label className="block text-sm font-medium text-gray-700 mb-1">
                            자동 배치 데이터 수집
                          </label>
                          <p className="text-xs text-gray-500">
                            5분마다 자동으로 캔들 데이터를 수집합니다.
                          </p>
                        </div>
                        <label className="relative inline-flex items-center cursor-pointer">
                          <input
                            type="checkbox"
                            checked={dataCollection.enabled}
                            onChange={handleDataCollectionToggle}
                            disabled={dataCollectionSaving}
                            className="sr-only peer"
                          />
                          <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                        </label>
                      </div>
                    </div>

                    {dataCollectionSettings && (
                      <div className="mt-4 p-4 bg-blue-50 rounded-md">
                        <h4 className="text-sm font-medium text-blue-900 mb-2">💡 안내</h4>
                        <ul className="text-xs text-blue-800 space-y-1">
                          <li>• 자동 배치 수집기는 5분마다 최신 캔들 데이터를 수집합니다.</li>
                          <li>• 수집된 데이터는 Market Snapshot 및 LLM 분석에 사용됩니다.</li>
                          <li>• 수집기를 중지해도 수동으로 데이터를 조회할 수 있습니다.</li>
                          {dataCollectionSettings.registered_jobs > 0 && (
                            <li>• 현재 {dataCollectionSettings.registered_jobs}개의 수집 작업이 등록되어 있습니다.</li>
                          )}
                        </ul>
                      </div>
                    )}
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Settings;

