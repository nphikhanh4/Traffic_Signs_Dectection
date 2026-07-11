import { useEffect, useMemo, useRef, useState } from 'react';
import { Sidebar, type ChatHistoryItem } from './components/Sidebar';
import { ChatHeader } from './components/ChatHeader';
import { WelcomeScreen } from './components/WelcomeScreen';
import { ChatMessage, LoadingMessage, type Message, type SignResult } from './components/ChatMessage';
import { ChatInput } from './components/ChatInput';
import { AuthScreen } from './components/AuthScreen';
import {
  api,
  clearStoredToken,
  getStoredToken,
  type ChatMessageDto,
  type ChatSession,
  type Detection,
  type User,
} from './api';

function formatTime(value?: string) {
  const date = value ? new Date(value) : new Date();
  return date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
}

function groupChat(updatedAt: string): ChatHistoryItem['group'] {
  const date = new Date(updatedAt);
  const now = new Date();
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const startOfYesterday = new Date(startOfToday);
  startOfYesterday.setDate(startOfYesterday.getDate() - 1);

  if (date >= startOfToday) return 'Hôm nay';
  if (date >= startOfYesterday) return 'Hôm qua';
  return 'Tuần này';
}

function categoryLabel(category?: string | null): SignResult['category'] {
  if (category?.includes('cấm')) return 'Cấm';
  if (category?.includes('nguy hiểm') || category?.includes('cảnh báo')) return 'Nguy hiểm';
  if (category?.includes('hiệu lệnh')) return 'Hiệu lệnh';
  return 'Chỉ dẫn';
}

function detectionToSignResult(detection: Detection | undefined, imageUrl?: string): SignResult | undefined {
  if (!detection || !detection.code || !detection.name) return undefined;
  return {
    imageUrl: imageUrl || '',
    bbox: detection.bbox,
    code: detection.code,
    name: detection.name,
    meaning: detection.meaning,
    actionRequired: detection.action_required,
    legalReference: detection.legal_reference,
    speedLimit: detection.speed_limit,
    confidence: Math.round(detection.confidence * 100),
    category: categoryLabel(detection.category),
  };
}

function detectionsToSignResults(detections: Detection[] | undefined, imageUrl?: string): SignResult[] {
  return (detections || [])
    .map((detection) => detectionToSignResult(detection, imageUrl))
    .filter((result): result is SignResult => Boolean(result));
}

function chatSessionToHistory(chat: ChatSession): ChatHistoryItem {
  return {
    id: String(chat.id),
    title: chat.title,
    timestamp: formatTime(chat.updated_at),
    group: groupChat(chat.updated_at),
  };
}

function dtoToMessage(message: ChatMessageDto): Message {
  return {
    id: String(message.id),
    role: message.role === 'assistant' ? 'ai' : 'user',
    content: message.content,
    timestamp: formatTime(message.created_at),
    imageUrl: message.image_url || undefined,
    annotatedImageUrl: message.annotated_image_url || undefined,
    signResults: message.role === 'assistant'
      ? detectionsToSignResults(message.detections, message.annotated_image_url || message.image_url || undefined)
      : undefined,
  };
}

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [chatHistory, setChatHistory] = useState<ChatHistoryItem[]>([]);
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [booting, setBooting] = useState(true);
  const [error, setError] = useState('');
  const [currentDetectedSigns, setCurrentDetectedSigns] = useState<string[]>([]);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const activeChatIdNumber = useMemo(() => (activeChatId ? Number(activeChatId) : null), [activeChatId]);

  useEffect(() => {
    const boot = async () => {
      const token = getStoredToken();
      if (!token) { setBooting(false); return; }
      try {
        const currentUser = await api.me();
        setUser(currentUser);
        await loadChats();
      } catch { clearStoredToken(); }
      finally { setBooting(false); }
    };
    boot();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [messages, isLoading]);

  const loadChats = async () => {
    const chats = await api.listChats();
    setChatHistory(chats.map(chatSessionToHistory));
  };

  const handleAuthenticated = async (authenticatedUser: User) => {
    setUser(authenticatedUser);
    setMessages([]);
    setActiveChatId(null);
    setCurrentDetectedSigns([]);
    await loadChats();
  };

  const handleLogout = () => {
    clearStoredToken();
    setUser(null);
    setMessages([]);
    setChatHistory([]);
    setActiveChatId(null);
    setCurrentDetectedSigns([]);
  };

  const handleNewChat = async () => {
    setMessages([]);
    setActiveChatId(null);
    setCurrentDetectedSigns([]);
    setError('');
  };

  const handleSelectChat = async (id: string) => {
    setIsLoading(true);
    setError('');
    try {
      const detail = await api.getChat(Number(id));
      setActiveChatId(id);
      setMessages(detail.messages.map(dtoToMessage));
      const latestDetectedSigns = [...detail.messages]
        .reverse()
        .find((message) => message.detected_signs?.length)?.detected_signs || [];
      setCurrentDetectedSigns(latestDetectedSigns);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Không thể tải lịch sử chat.');
    } finally { setIsLoading(false); }
  };

  const handleDeleteChat = async (id: string) => {
    const chat = chatHistory.find((item) => item.id === id);
    const confirmed = window.confirm(`Xóa đoạn chat "${chat?.title || 'này'}"?`);
    if (!confirmed) return;
    setError('');
    try {
      await api.deleteChat(Number(id));
      setChatHistory((prev) => prev.filter((chat) => chat.id !== id));
      if (activeChatId === id) { setMessages([]); setActiveChatId(null); setCurrentDetectedSigns([]); }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Không thể xóa đoạn chat.');
    }
  };

  const handleSuggestionClick = (suggestion: string) => {
    const suggestions: Record<string, string> = {
      meaning: 'Biển cấm đi ngược chiều có ý nghĩa gì?',
      vehicle: 'Tôi đi xe máy gặp biển cấm xe ô tô, tôi có được đi tiếp không?',
      speed: 'Tôi đang chạy 60km/h, gặp biển tốc độ tối đa cho phép 40, tôi phải làm gì?',
      parking: 'Biển cấm dừng xe và đỗ xe với biển cấm đỗ xe khác nhau thế nào?',
    };
    handleSendMessage(suggestions[suggestion] || 'Tôi cần tư vấn về biển báo giao thông.');
  };

  const handleSendMessage = async (content: string, image?: File) => {
    if (!content.trim() && !image) return;
    const imageUrl = image ? URL.createObjectURL(image) : undefined;
    const userMessage: Message = { id: `local-${Date.now()}`, role: 'user', content: content || 'Đã gửi ảnh biển báo', timestamp: formatTime(), imageUrl };
    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);
    setError('');
    try {
      if (image) {
        const userQuestion = content || 'Phân tích ảnh biển báo và hướng dẫn người tham gia giao thông.';
        const response = await api.analyzeImage(image, userQuestion, activeChatIdNumber);
        setActiveChatId(String(response.chat_id));
        setCurrentDetectedSigns(response.detections.map((d) => d.code).filter((c): c is string => Boolean(c)));
        setMessages((prev) => [...prev, {
          id: `ai-${Date.now()}`, role: 'ai', content: response.answer, timestamp: formatTime(),
          annotatedImageUrl: response.annotated_image || undefined,
          signResults: detectionsToSignResults(response.detections, imageUrl),
        }]);
      } else {
        const response = await api.chat(content, currentDetectedSigns, activeChatIdNumber);
        setActiveChatId(String(response.chat_id));
        setMessages((prev) => [...prev, { id: `ai-${Date.now()}`, role: 'ai', content: response.answer, timestamp: formatTime() }]);
      }
      await loadChats();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Không thể kết nối backend.');
    } finally { setIsLoading(false); }
  };

  if (booting) {
    return (
      <div
        className="h-screen flex flex-col items-center justify-center gap-5 animate-fadeIn"
        style={{ background: 'linear-gradient(135deg, #F0F4FF 0%, #E8F0FE 50%, #F0FFF4 100%)' }}
      >
        <div className="relative">
          <img
            src="/logo.png"
            alt="TrafficVision AI"
            className="w-16 h-16 rounded-2xl animate-float object-cover"
            style={{ boxShadow: '0 12px 32px rgba(0, 0, 0, 0.15)' }}
          />
          <div
            className="absolute -inset-3 rounded-3xl animate-pulseGlow"
            style={{ border: '2px solid rgba(37, 99, 235, 0.1)' }}
          />
        </div>
        <div className="text-center">
          <p style={{ color: '#334155', fontSize: '15px', fontWeight: 600 }}>TrafficVision AI</p>
          <p style={{ color: '#94A3B8', fontSize: '13px', marginTop: '4px' }}>Đang khởi tạo...</p>
        </div>
      </div>
    );
  }

  if (!user) return <AuthScreen onAuthenticated={handleAuthenticated} />;

  return (
    <div
      className="flex h-screen overflow-hidden"
      style={{ background: 'linear-gradient(160deg, #F0F4FF 0%, #F5F7FA 40%, #F0FFF4 100%)' }}
    >
      <Sidebar
        onNewChat={handleNewChat}
        chatHistory={chatHistory}
        activeChatId={activeChatId}
        onSelectChat={handleSelectChat}
        onDeleteChat={handleDeleteChat}
        user={user}
        onLogout={handleLogout}
      />

      <div className="flex-1 min-w-0 flex flex-col">
        <ChatHeader />

        {error && (
          <div
            className="mx-6 mt-4 flex items-center gap-2.5 rounded-2xl px-4 py-3 animate-fadeInDown"
            style={{
              background: 'linear-gradient(135deg, #FEF2F2 0%, #FEE2E2 100%)',
              border: '1px solid rgba(239, 68, 68, 0.12)',
              boxShadow: '0 4px 12px rgba(239, 68, 68, 0.08)',
              color: '#B91C1C',
              fontSize: '13.5px',
            }}
          >
            <div className="w-5 h-5 rounded-full flex items-center justify-center flex-shrink-0"
              style={{ background: 'rgba(239, 68, 68, 0.12)' }}>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#EF4444" strokeWidth="2.5" strokeLinecap="round">
                <circle cx="12" cy="12" r="10" /><line x1="12" y1="8" x2="12" y2="12" /><line x1="12" y1="16" x2="12.01" y2="16" />
              </svg>
            </div>
            {error}
          </div>
        )}

        <div className="flex-1 min-h-0 overflow-hidden">
          {messages.length === 0 ? (
            <WelcomeScreen onSuggestionClick={handleSuggestionClick} />
          ) : (
            <div className="h-full overflow-y-auto overflow-x-hidden px-6 py-6 pb-10 scrollbar-thin">
              <div className="max-w-4xl mx-auto">
                {messages.map((message, i) => (
                  <div
                    key={message.id}
                    className={message.role === 'user' ? 'animate-slideInRight' : 'animate-slideInLeft'}
                    style={{ animationDelay: `${Math.min(i * 40, 300)}ms` }}
                  >
                    <ChatMessage message={message} />
                  </div>
                ))}
                {isLoading && (
                  <div className="animate-fadeInUp">
                    <LoadingMessage />
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>
            </div>
          )}
        </div>

        <ChatInput onSendMessage={handleSendMessage} disabled={isLoading} />
      </div>
    </div>
  );
}
