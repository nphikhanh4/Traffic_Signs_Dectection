import { Download, Info, Sparkles } from 'lucide-react';

export function ChatHeader() {
  return (
    <div
      className="flex items-center justify-between px-6 flex-shrink-0"
      style={{
        height: '64px',
        background: 'rgba(255, 255, 255, 0.85)',
        backdropFilter: 'blur(12px)',
        WebkitBackdropFilter: 'blur(12px)',
        borderBottom: '1px solid rgba(0, 0, 0, 0.04)',
        boxShadow: '0 1px 8px rgba(0, 0, 0, 0.02)',
      }}
    >
      <div className="flex items-center gap-3">
        <div
          className="w-8 h-8 rounded-lg flex items-center justify-center"
          style={{ background: 'linear-gradient(135deg, rgba(37, 99, 235, 0.1) 0%, rgba(6, 182, 212, 0.1) 100%)' }}
        >
          <Sparkles size={16} color="#2563EB" />
        </div>
        <div>
          <h1 style={{ fontSize: '15px', fontWeight: 700, color: '#0F172A', letterSpacing: '-0.3px' }}>
            Nhận diện biển báo giao thông
          </h1>
          <p style={{ fontSize: '11px', color: '#94A3B8', marginTop: '1px' }}>
            Hỗ trợ bởi YOLOv11 & OpenAI
          </p>
        </div>
      </div>
      <div className="flex items-center gap-1">
        <button
          className="p-2 rounded-lg transition-all duration-200"
          onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(0,0,0,0.04)'; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
        >
          <Download size={17} color="#64748B" />
        </button>
        <button
          className="p-2 rounded-lg transition-all duration-200"
          onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(0,0,0,0.04)'; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
        >
          <Info size={17} color="#64748B" />
        </button>
      </div>
    </div>
  );
}
