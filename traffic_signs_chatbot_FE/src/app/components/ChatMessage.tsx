import { Avatar, AvatarFallback } from '@radix-ui/react-avatar';
import { Bot } from 'lucide-react';
import { SignResultCard } from './SignResultCard';

export interface Message {
  id: string;
  role: 'user' | 'ai';
  content: string;
  timestamp: string;
  signResult?: SignResult;
  signResults?: SignResult[];
  imageUrl?: string;
  annotatedImageUrl?: string;
}

export interface SignResult {
  imageUrl: string;
  bbox?: number[];
  code: string;
  name: string;
  meaning?: string | null;
  actionRequired?: string | null;
  legalReference?: string | null;
  speedLimit?: number | null;
  confidence: number;
  category: 'Cấm' | 'Nguy hiểm' | 'Hiệu lệnh' | 'Chỉ dẫn';
}

interface ChatMessageProps {
  message: Message;
}

export function ChatMessage({ message }: ChatMessageProps) {
  const isUser = message.role === 'user';

  return (
    <div className={`flex gap-3.5 mb-7 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>
      {/* Avatar */}
      {!isUser && (
        <div
          className="w-9 h-9 rounded-2xl flex items-center justify-center flex-shrink-0"
          style={{
            background: 'linear-gradient(135deg, #F59E0B 0%, #D97706 100%)',
            boxShadow: '0 4px 12px rgba(245, 158, 11, 0.3)',
          }}
        >
          <Bot size={17} color="white" />
        </div>
      )}
      {isUser && (
        <Avatar
          className="w-9 h-9 rounded-2xl overflow-hidden flex items-center justify-center flex-shrink-0"
          style={{
            background: 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)',
            boxShadow: '0 4px 12px rgba(37, 99, 235, 0.3)',
          }}
        >
          <AvatarFallback className="text-white font-semibold" style={{ fontSize: '12px' }}>
            NA
          </AvatarFallback>
        </Avatar>
      )}

      {/* Message content */}
      <div className={`flex flex-col ${isUser ? 'items-end' : 'items-start'}`} style={{ maxWidth: isUser ? '60%' : '75%' }}>
        <div
          className="px-5 py-3.5 transition-all duration-200"
          style={{
            background: isUser
              ? 'linear-gradient(135deg, #2563EB 0%, #1E40AF 100%)'
              : 'rgba(255, 255, 255, 0.85)',
            backdropFilter: isUser ? 'none' : 'blur(8px)',
            color: isUser ? '#FFFFFF' : '#1E293B',
            border: isUser ? 'none' : '1px solid rgba(255, 255, 255, 0.6)',
            boxShadow: isUser
              ? '0 6px 20px rgba(37, 99, 235, 0.25), 0 2px 4px rgba(37, 99, 235, 0.12)'
              : '0 4px 16px rgba(0, 0, 0, 0.04), 0 1px 3px rgba(0, 0, 0, 0.03)',
            fontSize: '14.5px',
            lineHeight: 1.75,
            borderRadius: isUser ? '22px 22px 6px 22px' : '22px 22px 22px 6px',
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.boxShadow = isUser
              ? '0 8px 28px rgba(37, 99, 235, 0.3), 0 3px 6px rgba(37, 99, 235, 0.15)'
              : '0 8px 24px rgba(0, 0, 0, 0.06), 0 2px 4px rgba(0, 0, 0, 0.04)';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.boxShadow = isUser
              ? '0 6px 20px rgba(37, 99, 235, 0.25), 0 2px 4px rgba(37, 99, 235, 0.12)'
              : '0 4px 16px rgba(0, 0, 0, 0.04), 0 1px 3px rgba(0, 0, 0, 0.03)';
          }}
        >
          {message.imageUrl && (
            <div className="mb-3">
              <img
                src={message.imageUrl}
                alt="Uploaded"
                className="rounded-xl max-w-full"
                style={{
                  maxHeight: '220px',
                  objectFit: 'cover',
                  boxShadow: '0 4px 12px rgba(0, 0, 0, 0.12)',
                }}
              />
            </div>
          )}
          <p style={{ whiteSpace: 'pre-wrap' }}>{message.content}</p>
        </div>

        {/* Annotated image */}
        {!isUser && message.annotatedImageUrl && (
          <div
            className="mt-3 rounded-2xl overflow-hidden transition-all duration-200"
            style={{
              background: '#FFFFFF',
              border: '1px solid rgba(0, 0, 0, 0.04)',
              boxShadow: '0 6px 24px rgba(0, 0, 0, 0.06), 0 2px 6px rgba(0, 0, 0, 0.03)',
              maxWidth: 'min(720px, 100%)',
            }}
            onMouseEnter={(e) => { e.currentTarget.style.boxShadow = '0 10px 32px rgba(0, 0, 0, 0.08), 0 3px 8px rgba(0, 0, 0, 0.04)'; }}
            onMouseLeave={(e) => { e.currentTarget.style.boxShadow = '0 6px 24px rgba(0, 0, 0, 0.06), 0 2px 6px rgba(0, 0, 0, 0.03)'; }}
          >
            <img
              src={message.annotatedImageUrl}
              alt="Ảnh đã vẽ khung nhận diện biển báo"
              className="block w-full h-auto"
              style={{ maxHeight: '520px', objectFit: 'contain' }}
            />
          </div>
        )}

        {/* Sign result cards */}
        {!isUser && (message.signResults?.length || message.signResult) && (
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {(message.signResults?.length ? message.signResults : message.signResult ? [message.signResult] : []).map((result, index) => (
              <SignResultCard key={`${result.code}-${index}`} {...result} />
            ))}
          </div>
        )}

        {/* Timestamp */}
        <div className="mt-2 px-1" style={{ fontSize: '11px', color: '#94A3B8', fontWeight: 500 }}>
          {message.timestamp}
        </div>
      </div>
    </div>
  );
}

export function LoadingMessage() {
  return (
    <div className="flex gap-3.5 mb-7">
      <div
        className="w-9 h-9 rounded-2xl flex items-center justify-center flex-shrink-0"
        style={{
          background: 'linear-gradient(135deg, #F59E0B 0%, #D97706 100%)',
          boxShadow: '0 4px 12px rgba(245, 158, 11, 0.3)',
        }}
      >
        <Bot size={17} color="white" />
      </div>

      <div
        className="px-6 py-5 flex gap-2 items-center"
        style={{
          background: 'rgba(255, 255, 255, 0.85)',
          backdropFilter: 'blur(8px)',
          border: '1px solid rgba(255, 255, 255, 0.6)',
          boxShadow: '0 4px 16px rgba(0, 0, 0, 0.04), 0 1px 3px rgba(0, 0, 0, 0.03)',
          borderRadius: '22px 22px 22px 6px',
        }}
      >
        <div className="flex gap-1.5">
          <div className="w-2.5 h-2.5 rounded-full animate-bounce" style={{ background: 'linear-gradient(135deg, #F59E0B, #D97706)', animationDelay: '0ms' }} />
          <div className="w-2.5 h-2.5 rounded-full animate-bounce" style={{ background: 'linear-gradient(135deg, #2563EB, #1D4ED8)', animationDelay: '150ms' }} />
          <div className="w-2.5 h-2.5 rounded-full animate-bounce" style={{ background: 'linear-gradient(135deg, #10B981, #059669)', animationDelay: '300ms' }} />
        </div>
        <span style={{ fontSize: '12.5px', color: '#94A3B8', marginLeft: '4px' }}>Đang phân tích...</span>
      </div>
    </div>
  );
}
