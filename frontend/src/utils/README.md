# 유틸리티 함수 및 상수

프론트엔드에서 공통으로 사용하는 유틸리티 함수와 상수를 모아둔 디렉토리입니다.

## 디렉토리 구조

```
utils/
├── constants.js      # 애플리케이션 전역 상수
├── formatters.js     # 포맷팅 유틸리티 함수
├── errorHandler.js   # 에러 처리 유틸리티 함수
├── validation.js     # 입력 검증 유틸리티 함수
└── README.md         # 이 파일
```

## constants.js

애플리케이션 전역에서 사용하는 상수들을 정의합니다.

### 주요 상수

- **COLORS**: TradingView 스타일 색상 상수
- **ORDER_TYPES**: 주문 타입 (BUY, SELL)
- **ORDER_METHODS**: 주문 방법 (MARKET, LIMIT)
- **ORDER_STATUS**: 주문 상태 (PENDING, EXECUTED, CANCELLED, FAILED)
- **ORDER_TYPE_LABELS**: 주문 타입 한글 표시
- **ORDER_METHOD_LABELS**: 주문 방법 한글 표시
- **ORDER_STATUS_LABELS**: 주문 상태 한글 표시
- **ORDER_STATUS_COLORS**: 주문 상태별 색상
- **API_CONFIG**: API 관련 설정
- **STORAGE_KEYS**: 로컬 스토리지 키

### 사용 예시

```javascript
import { COLORS, ORDER_TYPES, ORDER_TYPE_LABELS } from '../utils/constants';

// 색상 사용
<div style={{ color: COLORS.TEXT_PRIMARY }}>텍스트</div>

// 주문 타입 표시
<span>{ORDER_TYPE_LABELS[ORDER_TYPES.BUY]}</span> // "매수"
```

## formatters.js

데이터 포맷팅을 위한 유틸리티 함수들입니다.

### 주요 함수

- **formatCurrency(value, suffix)**: 숫자를 원화 형식으로 포맷팅
- **formatPercent(value, decimals, showSign)**: 숫자를 퍼센트 형식으로 포맷팅
- **formatNumber(value)**: 숫자를 천 단위 구분 형식으로 포맷팅
- **formatDate(date, options)**: 날짜를 한국어 형식으로 포맷팅
- **formatDateTime(date)**: 날짜와 시간을 한국어 형식으로 포맷팅
- **getProfitLossColor(profitLoss)**: 손익에 따른 색상 반환
- **formatProfitLoss(value, suffix)**: 손익을 부호 포함 형식으로 포맷팅

### 사용 예시

```javascript
import { formatCurrency, formatPercent, formatProfitLoss } from '../utils/formatters';

formatCurrency(1234567) // "1,234,567원"
formatPercent(12.345) // "+12.35%"
formatProfitLoss(1000) // "+1,000원"
formatProfitLoss(-1000) // "-1,000원"
```

## errorHandler.js

에러 처리를 위한 유틸리티 함수들입니다.

### 주요 함수

- **extractErrorMessage(error, defaultMessage)**: API 에러에서 메시지 추출
- **logError(error, context)**: 에러 로깅

### 사용 예시

```javascript
import { extractErrorMessage, logError } from '../utils/errorHandler';

try {
  await api.get('/api/data');
} catch (error) {
  const message = extractErrorMessage(error, '데이터를 불러오는데 실패했습니다.');
  logError(error, 'DataPage');
  toast.error(message);
}
```

## validation.js

입력 검증을 위한 유틸리티 함수들입니다.

### 주요 함수

- **validateSymbol(symbol)**: 종목코드 검증
- **validateQuantity(quantity)**: 수량 검증
- **validatePrice(price)**: 가격 검증
- **validateAccountNumber(accountNumber)**: 계좌번호 검증
- **validateAppKey(appKey)**: APP_KEY 검증
- **validateAppSecret(appSecret)**: APP_SECRET 검증

### 사용 예시

```javascript
import { validateSymbol, validateQuantity } from '../utils/validation';

const symbolError = validateSymbol(formData.symbol);
if (symbolError) {
  setErrors({ ...errors, symbol: symbolError });
  return;
}
```

## 코드 개선 가이드

### 1. 하드코딩된 값 제거

**Before:**
```javascript
<div style={{ color: '#d1d4dc' }}>텍스트</div>
```

**After:**
```javascript
import { COLORS } from '../utils/constants';
<div style={{ color: COLORS.TEXT_PRIMARY }}>텍스트</div>
```

### 2. 포맷팅 로직 통일

**Before:**
```javascript
{profitLoss.toLocaleString() + '원'}
```

**After:**
```javascript
import { formatCurrency } from '../utils/formatters';
{formatCurrency(profitLoss)}
```

### 3. 에러 처리 통일

**Before:**
```javascript
const errorMessage = error.response?.data?.detail || error.message || '오류 발생';
```

**After:**
```javascript
import { extractErrorMessage } from '../utils/errorHandler';
const errorMessage = extractErrorMessage(error, '오류 발생');
```

### 4. 검증 로직 재사용

**Before:**
```javascript
if (!symbol || symbol.trim() === '') {
  return '종목코드를 입력하세요.';
}
```

**After:**
```javascript
import { validateSymbol } from '../utils/validation';
const error = validateSymbol(symbol);
if (error) {
  return error;
}
```

## 주의사항

1. **상수는 불변**: `Object.freeze()`로 보호되어 있으므로 수정하지 마세요.
2. **포맷팅 함수는 null/undefined 안전**: null이나 undefined가 들어와도 '-'를 반환합니다.
3. **검증 함수는 일관성**: 모든 검증 함수는 에러 메시지 또는 null을 반환합니다.


