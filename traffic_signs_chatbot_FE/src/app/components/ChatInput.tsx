import { useState, useRef } from 'react';
import { ImageIcon, Camera, Send, X, Paperclip } from 'lucide-react';

interface ChatInputProps {
  onSendMessage: (message: string, image?: File) => void;
  disabled?: boolean;
}

export function ChatInput({ onSendMessage, disabled }: ChatInputProps) {
  const [message, setMessage] = useState('');
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [isFocused, setIsFocused] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleSend = () => {
    if (message.trim() || imageFile) {
      onSendMessage(message, imageFile || undefined);
      setMessage('');
      setImagePreview(null);
      setImageFile(null);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleImageSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setImageFile(file);
      const reader = new FileReader();
      reader.onloadend = () => setImagePreview(reader.result as string);
      reader.readAsDataURL(file);
    }
  };

  const removeImage = () => {
    setImagePreview(null);
    setImageFile(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const canSend = !disabled && (message.trim() || imageFile);

  return (
    <div
      className="px-6 py-4 flex-shrink-0"
      style={{
        background: 'linear-gradient(180deg, rgba(248, 250, 255, 0.6) 0%, rgba(255, 255, 255, 0.95) 100%)',
        backdropFilter: 'blur(8px)',
        boxShadow: '0 -4px 20px rgba(0, 0, 0, 0.03)',
      }}
    >
      <div className="max-w-4xl mx-auto">
        {/* Image preview */}
        {imagePreview && (
          <div className="mb-3 flex items-start gap-2">
            <div className="relative group">
              <img
                src={imagePreview}
                alt="Preview"
                className="rounded-xl"
                style={{
                  width: '72px',
                  height: '72px',
                  objectFit: 'cover',
                  boxShadow: '0 4px 12px rgba(0, 0, 0, 0.1)',
                  border: '2px solid rgba(255, 255, 255, 0.8)',
                }}
              />
              <button
                onClick={removeImage}
                className="absolute -top-1.5 -right-1.5 w-5 h-5 rounded-full flex items-center justify-center transition-all duration-200"
                style={{
                  background: '#EF4444',
                  boxShadow: '0 2px 6px rgba(239, 68, 68, 0.4)',
                }}
              >
                <X size={11} color="white" strokeWidth={3} />
              </button>
            </div>
          </div>
        )}

        {/* Input container */}
        <div
          className="flex items-center gap-2 px-4 py-2 rounded-2xl transition-all duration-300"
          style={{
            background: '#FFFFFF',
            border: isFocused ? '1.5px solid rgba(37, 99, 235, 0.3)' : '1.5px solid rgba(0, 0, 0, 0.06)',
            boxShadow: isFocused
              ? '0 4px 20px rgba(37, 99, 235, 0.08), 0 1px 4px rgba(0, 0, 0, 0.04), inset 0 1px 2px rgba(37, 99, 235, 0.04)'
              : '0 2px 8px rgba(0, 0, 0, 0.04), 0 0 1px rgba(0, 0, 0, 0.06)',
          }}
        >
          <input
            type="file"
            ref={fileInputRef}
            accept="image/*"
            onChange={handleImageSelect}
            className="hidden"
          />

          <button
            onClick={() => fileInputRef.current?.click()}
            className="p-2 rounded-xl transition-all duration-200 flex-shrink-0"
            disabled={disabled}
            onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(37, 99, 235, 0.06)'; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
          >
            <ImageIcon size={19} color="#64748B" />
          </button>

          <button
            className="p-2 rounded-xl transition-all duration-200 flex-shrink-0"
            disabled={disabled}
            onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(37, 99, 235, 0.06)'; }}
            onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
          >
            <Camera size={19} color="#64748B" />
          </button>

          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            onFocus={() => setIsFocused(true)}
            onBlur={() => setIsFocused(false)}
            placeholder="Nhập câu hỏi hoặc tải ảnh biển báo lên..."
            disabled={disabled}
            className="flex-1 outline-none bg-transparent min-w-0"
            style={{
              fontSize: '14.5px',
              color: '#0F172A',
            }}
          />

          <button
            onClick={handleSend}
            disabled={!canSend}
            className="rounded-xl flex items-center justify-center transition-all duration-200 flex-shrink-0"
            style={{
              width: '38px',
              height: '38px',
              background: canSend
                ? 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)'
                : 'rgba(0, 0, 0, 0.06)',
              boxShadow: canSend
                ? '0 4px 12px rgba(37, 99, 235, 0.3)'
                : 'none',
              cursor: canSend ? 'pointer' : 'default',
            }}
            onMouseEnter={(e) => { if (canSend) { e.currentTarget.style.boxShadow = '0 6px 16px rgba(37, 99, 235, 0.4)'; e.currentTarget.style.transform = 'scale(1.05)'; } }}
            onMouseLeave={(e) => { if (canSend) { e.currentTarget.style.boxShadow = '0 4px 12px rgba(37, 99, 235, 0.3)'; e.currentTarget.style.transform = 'scale(1)'; } }}
          >
            <Send size={16} color={canSend ? 'white' : '#94A3B8'} />
          </button>
        </div>
      </div>
    </div>
  );
}
