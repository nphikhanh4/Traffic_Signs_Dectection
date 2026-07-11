import { Search, Shield, Gauge, ArrowLeftRight, Sparkles } from 'lucide-react';

interface WelcomeScreenProps {
  onSuggestionClick: (suggestion: string) => void;
}

export function WelcomeScreen({ onSuggestionClick }: WelcomeScreenProps) {
  const suggestions = [
    {
      icon: Search,
      label: 'Cấm đi ngược chiều?',
      desc: 'Tra cứu ý nghĩa biển báo',
      action: 'meaning',
      gradient: 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)',
      shadow: 'rgba(37, 99, 235, 0.25)',
    },
    {
      icon: Shield,
      label: 'Xe máy gặp cấm ô tô?',
      desc: 'Kiểm tra có được đi tiếp không',
      action: 'vehicle',
      gradient: 'linear-gradient(135deg, #10B981 0%, #059669 100%)',
      shadow: 'rgba(16, 185, 129, 0.25)',
    },
    {
      icon: Gauge,
      label: 'Chạy 60 gặp giới hạn 40?',
      desc: 'Kiểm tra vi phạm tốc độ',
      action: 'speed',
      gradient: 'linear-gradient(135deg, #EF4444 0%, #DC2626 100%)',
      shadow: 'rgba(239, 68, 68, 0.25)',
    },
    {
      icon: ArrowLeftRight,
      label: 'Cấm dừng đỗ vs cấm đỗ?',
      desc: 'So sánh hai loại biển cấm',
      action: 'parking',
      gradient: 'linear-gradient(135deg, #F59E0B 0%, #D97706 100%)',
      shadow: 'rgba(245, 158, 11, 0.25)',
    },
  ];

  return (
    <div className="flex flex-col items-center justify-center h-full px-6 relative">
      {/* Subtle background decor */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="animate-blobMove" style={{
          position: 'absolute', top: '15%', right: '10%', width: '250px', height: '250px', borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(37, 99, 235, 0.04) 0%, transparent 70%)',
        }} />
        <div className="animate-blobMove" style={{
          position: 'absolute', bottom: '20%', left: '10%', width: '200px', height: '200px', borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(16, 185, 129, 0.04) 0%, transparent 70%)',
          animationDelay: '4s', animationDirection: 'reverse',
        }} />
      </div>

      <div className="flex flex-col items-center max-w-xl relative">
        {/* Floating icon */}
        <div className="mb-8 relative animate-fadeIn">
          <div
            className="absolute inset-0 rounded-full animate-pulseGlow"
            style={{ transform: 'scale(2.8)', opacity: 0.5 }}
          />
          <img
            src="/logo.png"
            alt="TrafficVision AI"
            className="w-20 h-20 rounded-2xl relative animate-float object-cover"
            style={{
              boxShadow: '0 16px 40px rgba(0, 0, 0, 0.15), 0 4px 10px rgba(0, 0, 0, 0.08)',
            }}
          />
        </div>

        {/* Heading */}
        <div className="animate-fadeInUp delay-100">
          <div className="flex items-center justify-center gap-2 mb-2">
            <Sparkles size={16} color="#F59E0B" />
            <span style={{ fontSize: '12px', fontWeight: 600, color: '#D97706', textTransform: 'uppercase', letterSpacing: '0.1em' }}>
              Trợ lý AI thông minh
            </span>
            <Sparkles size={16} color="#F59E0B" />
          </div>
          <h2
            className="text-center"
            style={{ fontSize: '26px', fontWeight: 800, color: '#0F172A', letterSpacing: '-0.5px', lineHeight: 1.3 }}
          >
            Xin chào! Tôi có thể giúp gì?
          </h2>
        </div>

        {/* Subtext */}
        <p
          className="mt-3 mb-10 text-center max-w-md animate-fadeInUp delay-200"
          style={{ fontSize: '15px', color: '#64748B', lineHeight: 1.7 }}
        >
          Tải ảnh biển báo để nhận diện, hoặc thử các câu hỏi bên dưới.
        </p>

        {/* Suggestion cards */}
        <div className="grid grid-cols-2 gap-3.5 w-full max-w-lg">
          {suggestions.map((suggestion, i) => {
            const Icon = suggestion.icon;
            return (
              <button
                key={suggestion.action}
                onClick={() => onSuggestionClick(suggestion.action)}
                className="group flex items-start gap-3.5 p-4 rounded-2xl text-left transition-all duration-300 animate-fadeInUp"
                style={{
                  background: 'rgba(255, 255, 255, 0.75)',
                  backdropFilter: 'blur(8px)',
                  border: '1px solid rgba(255, 255, 255, 0.6)',
                  boxShadow: '0 2px 10px rgba(0, 0, 0, 0.03), 0 0 1px rgba(0, 0, 0, 0.04)',
                  animationDelay: `${250 + i * 80}ms`,
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.boxShadow = '0 12px 32px rgba(0, 0, 0, 0.08), 0 2px 6px rgba(0, 0, 0, 0.03)';
                  e.currentTarget.style.transform = 'translateY(-3px)';
                  e.currentTarget.style.background = 'rgba(255, 255, 255, 0.95)';
                  e.currentTarget.style.borderColor = 'rgba(37, 99, 235, 0.12)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.boxShadow = '0 2px 10px rgba(0, 0, 0, 0.03), 0 0 1px rgba(0, 0, 0, 0.04)';
                  e.currentTarget.style.transform = 'translateY(0)';
                  e.currentTarget.style.background = 'rgba(255, 255, 255, 0.75)';
                  e.currentTarget.style.borderColor = 'rgba(255, 255, 255, 0.6)';
                }}
              >
                <div
                  className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 transition-transform duration-300 group-hover:scale-110"
                  style={{
                    background: suggestion.gradient,
                    boxShadow: `0 6px 14px ${suggestion.shadow}`,
                  }}
                >
                  <Icon size={18} color="white" />
                </div>
                <div className="min-w-0">
                  <div style={{ fontSize: '13.5px', fontWeight: 700, color: '#0F172A', lineHeight: 1.4 }}>
                    {suggestion.label}
                  </div>
                  <div style={{ fontSize: '12px', color: '#94A3B8', marginTop: '3px', lineHeight: 1.4 }}>
                    {suggestion.desc}
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
