import { logger } from '../utils/logger';

/**
 * 실시간 데이터 WebSocket 서비스
 */
class RealtimeService {
  constructor() {
    this.ws = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = Infinity; // 무한 재연결
    this.reconnectDelay = 1000; // 1초
    this.heartbeatInterval = null; // Heartbeat 타이머
    this.heartbeatTimeout = null; // Heartbeat 타임아웃
    this.listeners = new Map(); // 이벤트 리스너
    this.subscribedSymbols = new Set();
    this.isConnected = false;
    this.baseUrl = null; // 재연결용 URL 저장
  }

  /**
   * WebSocket 연결
   * @param {string} baseUrl - API 베이스 URL (예: http://localhost:8000)
   */
  connect(baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000') {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      logger.log('WebSocket이 이미 연결되어 있습니다.');
      return;
    }

    // 재연결용 baseUrl 저장
    this.baseUrl = baseUrl;

    // WebSocket URL 생성 (http -> ws, https -> wss)
    const wsUrl = baseUrl.replace(/^http/, 'ws') + '/api/realtime/ws';
    
    logger.log('WebSocket 연결 시도:', wsUrl);
    
    try {
      this.ws = new WebSocket(wsUrl);
      
      this.ws.onopen = () => {
        logger.log('WebSocket 연결 성공');
        this.isConnected = true;
        this.reconnectAttempts = 0;
        this._emit('connected');
        
        // Heartbeat 시작
        this._startHeartbeat();
        
        // 이전 구독 종목 재구독
        this.subscribedSymbols.forEach(symbol => {
          this.subscribe(symbol);
        });
      };
      
      this.ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          this._handleMessage(message);
        } catch (error) {
          logger.error('WebSocket 메시지 파싱 에러:', error);
        }
      };
      
      this.ws.onerror = (error) => {
        logger.error('WebSocket 에러:', error);
        this._emit('error', error);
      };
      
      this.ws.onclose = () => {
        logger.log('WebSocket 연결 종료');
        this.isConnected = false;
        this._stopHeartbeat();
        this._emit('disconnected');
        
        // 무한 재연결 (지수 백오프, 최대 30초 간격)
        this.reconnectAttempts++;
        const delay = Math.min(
          this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1),
          30000
        );
        logger.log(`${delay}ms 후 재연결 시도 (${this.reconnectAttempts}회)`);
        
        setTimeout(() => this.connect(this.baseUrl), delay);
      };
    } catch (error) {
      logger.error('WebSocket 연결 실패:', error);
      this._emit('error', error);
    }
  }

  /**
   * WebSocket 연결 종료
   */
  disconnect() {
    this._stopHeartbeat();
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.isConnected = false;
    this.subscribedSymbols.clear();
  }

  /**
   * 종목 구독
   * @param {string} symbol - 종목 코드
   */
  subscribe(symbol) {
    if (!this.isConnected || !this.ws) {
      logger.warn('WebSocket이 연결되지 않았습니다. 연결 후 구독하세요.');
      return;
    }

    this.subscribedSymbols.add(symbol);
    
    this.ws.send(JSON.stringify({
      action: 'subscribe',
      symbol: symbol
    }));
  }

  /**
   * 종목 구독 해제
   * @param {string} symbol - 종목 코드
   */
  unsubscribe(symbol) {
    if (!this.isConnected || !this.ws) {
      return;
    }

    this.subscribedSymbols.delete(symbol);
    
    if (this.ws) {
      this.ws.send(JSON.stringify({
        action: 'unsubscribe',
        symbol: symbol
      }));
    }
  }

  /**
   * 메시지 처리
   * @param {object} message - 수신한 메시지
   */
  _handleMessage(message) {
    const { type, data } = message;

    // Heartbeat/Pong 처리
    if (type === 'pong' || type === 'heartbeat') {
      // Heartbeat 타임아웃 취소
      if (this.heartbeatTimeout) {
        clearTimeout(this.heartbeatTimeout);
        this.heartbeatTimeout = null;
      }
      return;
    }

    switch (type) {
      case 'initial_data':
        // 초기 데이터 (캐시된 가격 정보)
        this._emit('initial_data', data);
        break;
      
      case 'price_update':
        // 가격 업데이트
        this._emit('price_update', data);
        break;
      
      case 'subscribed':
        logger.log(`종목 구독 완료: ${data.symbol}`);
        this._emit('subscribed', data.symbol);
        break;
      
      case 'unsubscribed':
        logger.log(`종목 구독 해제 완료: ${data.symbol}`);
        this._emit('unsubscribed', data.symbol);
        break;
      
      case 'error':
        logger.error('WebSocket 에러:', data.message);
        this._emit('error', data);
        break;
      
      default:
        logger.warn('알 수 없는 메시지 타입:', type);
    }
  }

  /**
   * 이벤트 리스너 추가
   * @param {string} event - 이벤트 이름 (connected, disconnected, price_update, error 등)
   * @param {function} callback - 콜백 함수
   */
  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event).push(callback);
  }

  /**
   * 이벤트 리스너 제거
   * @param {string} event - 이벤트 이름
   * @param {function} callback - 콜백 함수
   */
  off(event, callback) {
    if (!this.listeners.has(event)) {
      return;
    }
    const callbacks = this.listeners.get(event);
    const index = callbacks.indexOf(callback);
    if (index > -1) {
      callbacks.splice(index, 1);
    }
  }

  /**
   * 이벤트 발생
   * @param {string} event - 이벤트 이름
   * @param {...any} args - 인자
   */
  _emit(event, ...args) {
    if (this.listeners.has(event)) {
      this.listeners.get(event).forEach(callback => {
        try {
          callback(...args);
        } catch (error) {
          logger.error(`이벤트 리스너 에러 (${event}):`, error);
        }
      });
    }
  }

  /**
   * Heartbeat 시작
   * 20초마다 ping 전송, 10초 안에 pong 안 오면 재연결
   */
  _startHeartbeat() {
    this._stopHeartbeat();
    
    // 20초마다 ping 전송
    this.heartbeatInterval = setInterval(() => {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        this.ws.send(JSON.stringify({ action: 'ping' }));
        
        // 10초 안에 pong 안 오면 재연결
        this.heartbeatTimeout = setTimeout(() => {
          logger.warn('Heartbeat timeout - 재연결 시도');
          this.ws.close();
        }, 10000);
      }
    }, 20000);
  }

  /**
   * Heartbeat 중지
   */
  _stopHeartbeat() {
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval);
      this.heartbeatInterval = null;
    }
    if (this.heartbeatTimeout) {
      clearTimeout(this.heartbeatTimeout);
      this.heartbeatTimeout = null;
    }
  }
}

// 싱글톤 인스턴스
export const realtimeService = new RealtimeService();

