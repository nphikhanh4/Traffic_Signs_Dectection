const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
const TOKEN_KEY = 'traffic_signs_auth_token';

export interface User {
  id: number;
  username: string;
  full_name?: string | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface ChatSession {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatMessageDto {
  id: number;
  chat_id: number;
  role: 'user' | 'assistant';
  content: string;
  detected_signs: string[];
  detections: Detection[];
  image_url?: string | null;
  annotated_image_url?: string | null;
  created_at: string;
}

export interface ChatDetail {
  chat: ChatSession;
  messages: ChatMessageDto[];
}

export interface Detection {
  code: string | null;
  label: string;
  name: string | null;
  speed_limit?: number | null;
  ocr_error?: string | null;
  ocr_text?: string | null;
  ocr_candidates?: number[];
  ocr_visual_candidate?: number | null;
  ocr_visual_debug?: Record<string, unknown>;
  confidence: number;
  bbox: number[];
  meaning?: string | null;
  action_required?: string | null;
  category?: string | null;
  legal_reference?: string | null;
}

export interface RagSource {
  score: number;
  code?: string;
  name?: string;
  category?: string;
  meaning?: string;
  action_required?: string;
  legal_reference?: string;
}

export interface ChatResponse {
  answer: string;
  signs: Record<string, unknown>[];
  chat_id: number;
  detections?: Detection[];
  annotated_image?: string | null;
  rag_sources: RagSource[];
}

export interface DetectResponse {
  count: number;
  detections: Detection[];
  annotated_image?: string | null;
}

export interface AnalyzeImageResponse {
  count: number;
  detections: Detection[];
  answer: string;
  annotated_image?: string | null;
  chat_id: number;
  rag_sources: RagSource[];
}

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function storeToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearStoredToken() {
  localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => null);
    const message = errorBody?.detail || `HTTP ${response.status}`;
    throw new Error(Array.isArray(message) ? message.map((item) => item.msg).join('\n') : message);
  }

  return response.json() as Promise<T>;
}

export const api = {
  async register(username: string, password: string, fullName?: string) {
    return request<AuthResponse>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, password, full_name: fullName || null }),
    });
  },

  async login(username: string, password: string) {
    return request<AuthResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  },

  async me() {
    return request<User>('/api/auth/me');
  },

  async createChat(title?: string) {
    return request<ChatSession>('/api/chats', {
      method: 'POST',
      body: JSON.stringify({ title: title || null }),
    });
  },

  async listChats() {
    return request<ChatSession[]>('/api/chats');
  },

  async getChat(chatId: number) {
    return request<ChatDetail>(`/api/chats/${chatId}`);
  },

  async deleteChat(chatId: number) {
    return request<{ deleted: boolean }>(`/api/chats/${chatId}`, {
      method: 'DELETE',
    });
  },

  async chat(message: string, detectedSigns: string[], chatId?: number | null) {
    return request<ChatResponse>('/api/chat', {
      method: 'POST',
      body: JSON.stringify({
        message,
        detected_signs: detectedSigns,
        chat_id: chatId || null,
      }),
    });
  },

  async analyzeImage(file: File, message: string, chatId?: number | null) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('message', message || 'Phân tích ảnh biển báo và hướng dẫn người tham gia giao thông.');
    if (chatId) {
      formData.append('chat_id', String(chatId));
    }

    return request<AnalyzeImageResponse>('/api/analyze-image', {
      method: 'POST',
      body: formData,
    });
  },
};
