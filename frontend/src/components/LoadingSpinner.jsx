/**
 * 재사용 가능한 로딩 스피너 컴포넌트 - TradingView 스타일
 */
const LoadingSpinner = ({ size = 'md', fullScreen = false, text = '로딩 중...' }) => {
  const sizeClasses = {
    sm: 'w-4 h-4',
    md: 'w-8 h-8',
    lg: 'w-12 h-12',
  };

  const spinner = (
    <div className="flex flex-col items-center justify-center gap-2">
      <div
        className={`${sizeClasses[size]} border-4 rounded-full animate-spin`}
        style={{
          borderColor: '#2a2e39',
          borderTopColor: '#2962ff',
        }}
      />
      {text && <p className="text-sm" style={{ color: '#868993' }}>{text}</p>}
    </div>
  );

  if (fullScreen) {
    return (
      <div 
        className="flex items-center justify-center min-h-screen"
        style={{ backgroundColor: '#131722' }}
      >
        {spinner}
      </div>
    );
  }

  return spinner;
};

export default LoadingSpinner;

