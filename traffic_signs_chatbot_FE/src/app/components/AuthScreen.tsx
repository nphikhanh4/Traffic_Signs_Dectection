import { useState } from 'react';
import { AlertCircle, ArrowRight, Eye, EyeOff, Loader2, Lock, LogIn, ShieldCheck, User, UserPlus } from 'lucide-react';
import { api, storeToken, type User as AuthUser } from '../api';

interface AuthScreenProps {
  onAuthenticated: (user: AuthUser) => void;
}

export function AuthScreen({ onAuthenticated }: AuthScreenProps) {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [focusedField, setFocusedField] = useState<string | null>(null);

  const submit = async () => {
    if (!username.trim() || !password.trim()) {
      setError('Vui lòng điền đầy đủ thông tin để tiếp tục.');
      return;
    }
    setIsLoading(true);
    setError('');
    try {
      const response = mode === 'login'
        ? await api.login(username.trim(), password)
        : await api.register(username.trim(), password, fullName.trim() || undefined);
      storeToken(response.access_token);
      onAuthenticated(response.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Đã có lỗi xảy ra, vui lòng thử lại.');
    } finally { setIsLoading(false); }
  };

  const switchMode = (nextMode: 'login' | 'register') => {
    setMode(nextMode);
    setError('');
  };

  const inputStyle = (field: string) => ({
    border: focusedField === field ? '1.5px solid #3B82F6' : '1.5px solid rgba(0,0,0,0.07)',
    background: focusedField === field ? '#FFFFFF' : '#F8FAFD',
    color: '#0F172A',
    fontSize: '14px',
    transition: 'all 0.25s cubic-bezier(0.4, 0, 0.2, 1)',
    boxShadow: focusedField === field ? '0 0 0 3px rgba(59, 130, 246, 0.08), 0 2px 8px rgba(59, 130, 246, 0.06)' : '0 1px 2px rgba(0,0,0,0.02)',
  });

  const features = [
    { icon: '📸', title: 'Phân tích ảnh tức thì', desc: 'Nhận diện biển báo và vùng phát hiện chính xác.', color: 'rgba(239,68,68,0.15)' },
    { icon: '💬', title: 'Hỏi tiếp tự nhiên', desc: 'Đặt câu hỏi dựa trên ảnh và lịch sử chat của bạn.', color: 'rgba(59,130,246,0.15)' },
    { icon: '📚', title: 'Tri thức có căn cứ', desc: 'Câu trả lời tra cứu từ cơ sở tri thức chuyên ngành.', color: 'rgba(16,185,129,0.15)' },
  ];

  return (
    <div
      className="min-h-screen px-4 py-6 md:px-8 relative overflow-hidden"
      style={{
        background: 'linear-gradient(135deg, #EEF2FF 0%, #E0F2FE 35%, #ECFDF5 70%, #FEF3C7 100%)',
        backgroundSize: '400% 400%',
        animation: 'gradientShift 15s ease infinite',
      }}
    >
      {/* Floating background blobs */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="animate-blobMove" style={{
          position: 'absolute', top: '10%', left: '5%', width: '400px', height: '400px', borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(99,102,241,0.08) 0%, transparent 70%)',
        }} />
        <div className="animate-blobMove" style={{
          position: 'absolute', bottom: '10%', right: '10%', width: '350px', height: '350px', borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(16,185,129,0.08) 0%, transparent 70%)',
          animationDelay: '4s', animationDirection: 'reverse',
        }} />
        <div className="animate-blobMove" style={{
          position: 'absolute', top: '50%', left: '50%', width: '300px', height: '300px', borderRadius: '50%',
          background: 'radial-gradient(circle, rgba(245,158,11,0.06) 0%, transparent 70%)',
          animationDelay: '8s',
        }} />
      </div>

      <div className="relative mx-auto grid min-h-[calc(100vh-3rem)] w-full max-w-6xl items-center gap-8 lg:grid-cols-[1.1fr_0.9fr]">

        {/* Left Panel */}
        <section
          className="hidden h-full min-h-[620px] overflow-hidden rounded-3xl lg:flex animate-fadeIn"
          style={{
            background: 'linear-gradient(160deg, #0F172A 0%, #1E293B 50%, #0F172A 100%)',
            boxShadow: '0 32px 80px rgba(15, 23, 42, 0.35), 0 8px 20px rgba(15, 23, 42, 0.2)',
          }}
        >
          <div className="relative flex h-full w-full flex-col justify-between p-11">
            {/* Ambient blobs */}
            <div className="pointer-events-none absolute inset-0 overflow-hidden">
              <div className="animate-blobMove" style={{
                position: 'absolute', top: '-80px', left: '-60px', width: '350px', height: '350px', borderRadius: '50%',
                background: 'radial-gradient(circle, rgba(239,68,68,0.18) 0%, transparent 70%)',
              }} />
              <div className="animate-blobMove" style={{
                position: 'absolute', bottom: '20px', right: '-50px', width: '280px', height: '280px', borderRadius: '50%',
                background: 'radial-gradient(circle, rgba(16,185,129,0.15) 0%, transparent 70%)',
                animationDelay: '5s', animationDirection: 'reverse',
              }} />
              <div className="animate-blobMove" style={{
                position: 'absolute', top: '40%', left: '50%', width: '220px', height: '220px', borderRadius: '50%',
                background: 'radial-gradient(circle, rgba(59,130,246,0.12) 0%, transparent 70%)',
                animationDelay: '3s',
              }} />
            </div>

            {/* Logo + Hero */}
            <div className="relative">
              <div className="mb-10 flex items-center gap-3 animate-fadeInUp">
                <img
                  src="/logo.png"
                  alt="TrafficVision AI"
                  style={{
                    width: '48px', height: '48px', borderRadius: '16px',
                    boxShadow: '0 8px 24px rgba(0,0,0,0.25)',
                    objectFit: 'cover', flexShrink: 0,
                  }}
                />
                <div>
                  <div style={{ color: '#FFFFFF', fontSize: '19px', fontWeight: 800, letterSpacing: '-0.3px' }}>
                    TrafficVision <span style={{ color: 'rgba(255,255,255,0.35)', fontWeight: 400 }}>AI</span>
                  </div>
                  <div style={{ color: 'rgba(255,255,255,0.4)', fontSize: '12px', marginTop: '2px' }}>
                    Nhận diện & tư vấn biển báo
                  </div>
                </div>
              </div>

              <h1
                className="animate-fadeInUp delay-100"
                style={{
                  color: '#FFFFFF', fontSize: '38px', fontWeight: 800,
                  lineHeight: 1.15, letterSpacing: '-0.6px', maxWidth: '440px',
                }}
              >
                Lái xe an toàn hơn —{' '}
                <span style={{
                  background: 'linear-gradient(135deg, #60A5FA 0%, #34D399 100%)',
                  WebkitBackgroundClip: 'text',
                  WebkitTextFillColor: 'transparent',
                }}>
                  mỗi ngày.
                </span>
              </h1>
              <p className="mt-5 max-w-md animate-fadeInUp delay-200" style={{ color: 'rgba(255,255,255,0.5)', fontSize: '15px', lineHeight: 1.8 }}>
                Chụp ảnh biển báo, nhận phân tích tức thì và tra cứu lịch sử hội thoại bất cứ lúc nào.
              </p>
            </div>

            {/* Feature cards */}
            <div className="relative grid gap-3">
              {features.map((item, i) => (
                <div
                  key={item.title}
                  className={`flex items-center gap-4 rounded-2xl px-5 py-4 transition-all duration-300 animate-fadeInUp`}
                  style={{
                    background: 'rgba(255,255,255,0.04)',
                    border: '1px solid rgba(255,255,255,0.06)',
                    backdropFilter: 'blur(8px)',
                    animationDelay: `${300 + i * 100}ms`,
                    cursor: 'default',
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.background = 'rgba(255,255,255,0.08)';
                    e.currentTarget.style.border = '1px solid rgba(255,255,255,0.12)';
                    e.currentTarget.style.transform = 'translateX(6px)';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.background = 'rgba(255,255,255,0.04)';
                    e.currentTarget.style.border = '1px solid rgba(255,255,255,0.06)';
                    e.currentTarget.style.transform = 'translateX(0)';
                  }}
                >
                  <div style={{
                    width: '42px', height: '42px', borderRadius: '12px',
                    background: item.color,
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontSize: '20px', flexShrink: 0,
                  }}>
                    {item.icon}
                  </div>
                  <div>
                    <div style={{ color: '#FFFFFF', fontSize: '14px', fontWeight: 700 }}>{item.title}</div>
                    <div style={{ color: 'rgba(255,255,255,0.45)', fontSize: '13px', marginTop: '2px' }}>{item.desc}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Right Panel - Form */}
        <main className="flex justify-center">
          <div className="w-full max-w-[440px]">

            {/* Mobile logo */}
            <div className="mb-6 flex items-center justify-center gap-3 lg:hidden animate-fadeInDown">
              <img
                src="/logo.png"
                alt="TrafficVision AI"
                style={{
                  width: '42px', height: '42px', borderRadius: '14px',
                  boxShadow: '0 6px 16px rgba(0,0,0,0.15)',
                  objectFit: 'cover',
                }}
              />
              <div>
                <div style={{ color: '#0F172A', fontSize: '18px', fontWeight: 800 }}>TrafficVision AI</div>
                <div style={{ color: '#64748B', fontSize: '12px' }}>Nhận diện biển báo giao thông</div>
              </div>
            </div>

            <div
              className="rounded-3xl p-8 sm:p-10 animate-scaleIn"
              style={{
                background: 'rgba(255, 255, 255, 0.85)',
                backdropFilter: 'blur(20px)',
                WebkitBackdropFilter: 'blur(20px)',
                border: '1px solid rgba(255, 255, 255, 0.6)',
                boxShadow: '0 24px 64px rgba(15, 23, 42, 0.08), 0 8px 20px rgba(15, 23, 42, 0.04), 0 0 0 1px rgba(0,0,0,0.02)',
              }}
            >
              <div className="mb-8">
                <div
                  className="mb-4 inline-flex items-center gap-1.5 rounded-full px-3 py-1"
                  style={{ background: 'rgba(37,99,235,0.08)', color: '#2563EB', fontSize: '12px', fontWeight: 600 }}
                >
                  <ShieldCheck size={13} />
                  Kết nối bảo mật
                </div>
                <h2 style={{ color: '#0F172A', fontSize: '28px', fontWeight: 800, lineHeight: 1.2, letterSpacing: '-0.5px' }}>
                  {mode === 'login' ? 'Chào mừng trở lại' : 'Tạo tài khoản mới'}
                </h2>
                <p className="mt-2" style={{ color: '#64748B', fontSize: '14.5px', lineHeight: 1.7 }}>
                  {mode === 'login'
                    ? 'Đăng nhập để tiếp tục hội thoại và xem lịch sử phân tích.'
                    : 'Chỉ mất vài giây - lưu lịch sử phân tích mọi lúc, mọi nơi.'}
                </p>
              </div>

              {/* Tab switcher */}
              <div
                className="mb-7 grid grid-cols-2 rounded-2xl p-1.5"
                style={{ background: 'rgba(241, 245, 249, 0.8)' }}
              >
                {(['login', 'register'] as const).map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => switchMode(m)}
                    className="rounded-xl py-2.5 transition-all duration-300"
                    style={{
                      background: mode === m ? '#FFFFFF' : 'transparent',
                      color: mode === m ? '#0F172A' : '#94A3B8',
                      boxShadow: mode === m ? '0 2px 10px rgba(0,0,0,0.06), 0 1px 3px rgba(0,0,0,0.04)' : 'none',
                      fontSize: '14px',
                      fontWeight: 700,
                      transform: mode === m ? 'scale(1)' : 'scale(0.98)',
                    }}
                  >
                    {m === 'login' ? 'Đăng nhập' : 'Đăng ký'}
                  </button>
                ))}
              </div>

              {/* Form fields */}
              <div className="space-y-4">
                {mode === 'register' && (
                  <label className="block animate-fadeInUp">
                    <span className="mb-1.5 block" style={{ color: '#334155', fontSize: '13px', fontWeight: 600 }}>Họ và tên</span>
                    <div className="relative">
                      <User className="absolute left-3.5 top-1/2 -translate-y-1/2 transition-colors duration-200" size={16} color={focusedField === 'fullName' ? '#3B82F6' : '#94A3B8'} />
                      <input
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Nguyễn Văn A"
                        className="h-12 w-full rounded-xl pl-10 pr-4 outline-none"
                        style={inputStyle('fullName')}
                        onFocus={() => setFocusedField('fullName')}
                        onBlur={() => setFocusedField(null)}
                      />
                    </div>
                  </label>
                )}

                <label className="block">
                  <span className="mb-1.5 block" style={{ color: '#334155', fontSize: '13px', fontWeight: 600 }}>Tên đăng nhập</span>
                  <div className="relative">
                    <User className="absolute left-3.5 top-1/2 -translate-y-1/2 transition-colors duration-200" size={16} color={focusedField === 'username' ? '#3B82F6' : '#94A3B8'} />
                    <input
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      placeholder="Nhập tên đăng nhập"
                      className="h-12 w-full rounded-xl pl-10 pr-4 outline-none"
                      style={inputStyle('username')}
                      onFocus={() => setFocusedField('username')}
                      onBlur={() => setFocusedField(null)}
                    />
                  </div>
                </label>

                <label className="block">
                  <span className="mb-1.5 block" style={{ color: '#334155', fontSize: '13px', fontWeight: 600 }}>Mật khẩu</span>
                  <div className="relative">
                    <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 transition-colors duration-200" size={16} color={focusedField === 'password' ? '#3B82F6' : '#94A3B8'} />
                    <input
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      onKeyDown={(e) => { if (e.key === 'Enter') submit(); }}
                      type={showPassword ? 'text' : 'password'}
                      placeholder="Nhập mật khẩu"
                      className="h-12 w-full rounded-xl pl-10 pr-11 outline-none"
                      style={inputStyle('password')}
                      onFocus={() => setFocusedField('password')}
                      onBlur={() => setFocusedField(null)}
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 p-1 rounded-lg transition-all duration-200"
                      onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(0,0,0,0.04)'; }}
                      onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
                      tabIndex={-1}
                    >
                      {showPassword ? <EyeOff size={16} color="#94A3B8" /> : <Eye size={16} color="#94A3B8" />}
                    </button>
                  </div>
                </label>
              </div>

              {/* Error */}
              {error && (
                <div
                  className="mt-5 flex gap-2.5 rounded-xl px-4 py-3 animate-fadeInUp"
                  style={{ background: 'rgba(254, 226, 226, 0.6)', color: '#B91C1C', fontSize: '13px', lineHeight: 1.55, border: '1px solid rgba(239, 68, 68, 0.1)' }}
                >
                  <AlertCircle size={16} className="mt-0.5 flex-shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              {/* Submit button */}
              <button
                type="button"
                onClick={submit}
                disabled={isLoading}
                className="mt-7 flex h-12 w-full items-center justify-center gap-2 rounded-xl transition-all duration-300 disabled:opacity-60"
                style={{
                  background: 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)',
                  color: '#FFFFFF',
                  fontSize: '15px',
                  fontWeight: 700,
                  boxShadow: '0 8px 24px rgba(37,99,235,0.3), 0 2px 6px rgba(37,99,235,0.2)',
                  letterSpacing: '-0.2px',
                }}
                onMouseEnter={(e) => {
                  if (!isLoading) {
                    e.currentTarget.style.boxShadow = '0 12px 32px rgba(37,99,235,0.4), 0 4px 8px rgba(37,99,235,0.25)';
                    e.currentTarget.style.transform = 'translateY(-1px)';
                  }
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.boxShadow = '0 8px 24px rgba(37,99,235,0.3), 0 2px 6px rgba(37,99,235,0.2)';
                  e.currentTarget.style.transform = 'translateY(0)';
                }}
              >
                {isLoading ? <Loader2 size={18} className="animate-spin" /> : mode === 'login' ? <LogIn size={17} /> : <UserPlus size={17} />}
                {mode === 'login' ? 'Đăng nhập' : 'Tạo tài khoản'}
                {!isLoading && <ArrowRight size={16} />}
              </button>

              <p className="mt-6 text-center" style={{ color: '#94A3B8', fontSize: '13.5px' }}>
                {mode === 'login' ? 'Chưa có tài khoản?' : 'Đã có tài khoản?'}{' '}
                <button
                  type="button"
                  onClick={() => switchMode(mode === 'login' ? 'register' : 'login')}
                  className="transition-colors duration-200"
                  style={{ color: '#2563EB', fontWeight: 700 }}
                  onMouseEnter={(e) => { e.currentTarget.style.color = '#1D4ED8'; }}
                  onMouseLeave={(e) => { e.currentTarget.style.color = '#2563EB'; }}
                >
                  {mode === 'login' ? 'Đăng ký ngay' : 'Đăng nhập'}
                </button>
              </p>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
