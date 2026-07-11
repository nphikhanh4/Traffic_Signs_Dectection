import { ChevronLeft, ChevronRight, MessageSquarePlus, Settings, LogOut, MessageSquare, Trash2 } from 'lucide-react';
import { Avatar, AvatarFallback } from '@radix-ui/react-avatar';
import { useState } from 'react';
import type { User as AppUser } from '../api';

export interface ChatHistoryItem {
  id: string;
  title: string;
  timestamp: string;
  group: 'Hôm nay' | 'Hôm qua' | 'Tuần này';
}

interface SidebarProps {
  onNewChat: () => void;
  chatHistory: ChatHistoryItem[];
  activeChatId: string | null;
  onSelectChat: (id: string) => void;
  onDeleteChat: (id: string) => void;
  user: AppUser;
  onLogout: () => void;
}

export function Sidebar({ onNewChat, chatHistory, activeChatId, onSelectChat, onDeleteChat, user, onLogout }: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);

  const groupedChats = chatHistory.reduce((acc, chat) => {
    if (!acc[chat.group]) acc[chat.group] = [];
    acc[chat.group].push(chat);
    return acc;
  }, {} as Record<string, ChatHistoryItem[]>);

  return (
    <div
      className="h-full flex flex-col transition-all duration-300 relative"
      style={{
        width: collapsed ? '68px' : '288px',
        background: 'linear-gradient(180deg, #FFFFFF 0%, #F8FAFF 100%)',
        boxShadow: '2px 0 20px rgba(0, 0, 0, 0.04), 1px 0 4px rgba(0, 0, 0, 0.02)',
      }}
    >
      {/* Top gradient accent */}
      <div
        className="h-[3px] flex-shrink-0"
        style={{
          background: 'linear-gradient(90deg, #2563EB 0%, #06B6D4 50%, #10B981 100%)',
        }}
      />

      {/* Logo area */}
      <div
        className={`flex flex-shrink-0 ${collapsed ? 'flex-col items-center gap-2 p-3' : 'items-center justify-between p-4'}`}
        style={{ borderBottom: '1px solid rgba(0, 0, 0, 0.04)' }}
      >
        {!collapsed ? (
          <div className="flex items-center gap-3">
            <img
              src="/logo.png"
              alt="TrafficVision AI"
              className="w-10 h-10 rounded-xl flex-shrink-0 object-cover"
              style={{ boxShadow: '0 4px 12px rgba(0, 0, 0, 0.12)' }}
            />
            <div>
              <span style={{ fontWeight: 700, fontSize: '15px', color: '#0F172A', letterSpacing: '-0.3px' }}>
                TrafficVision
              </span>
              <span style={{ fontWeight: 400, fontSize: '15px', color: '#94A3B8', marginLeft: '4px' }}>AI</span>
            </div>
          </div>
        ) : (
          <img
            src="/logo.png"
            alt="TrafficVision AI"
            className="w-10 h-10 rounded-xl object-cover"
            style={{ boxShadow: '0 4px 12px rgba(0, 0, 0, 0.12)' }}
          />
        )}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className={`p-1.5 rounded-lg transition-all duration-200 ${collapsed ? 'w-full flex items-center justify-center' : ''}`}
          style={{ background: 'rgba(0,0,0,0.03)' }}
          onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(0,0,0,0.06)'; }}
          onMouseLeave={(e) => { e.currentTarget.style.background = 'rgba(0,0,0,0.03)'; }}
        >
          {collapsed ? <ChevronRight size={16} color="#64748B" /> : <ChevronLeft size={18} color="#64748B" />}
        </button>
      </div>

      {/* New Chat Button */}
      <div className={`${collapsed ? 'p-2' : 'px-3 pt-4 pb-2'} flex-shrink-0`}>
        <button
          onClick={onNewChat}
          className="w-full flex items-center justify-center gap-2 rounded-xl transition-all duration-200"
          style={{
            background: 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)',
            color: 'white',
            height: '44px',
            fontWeight: 600,
            fontSize: '14px',
            boxShadow: '0 4px 14px rgba(37, 99, 235, 0.35), 0 1px 3px rgba(37, 99, 235, 0.2)',
            letterSpacing: '-0.2px',
          }}
          onMouseEnter={(e) => { e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.45), 0 2px 4px rgba(37, 99, 235, 0.3)'; e.currentTarget.style.transform = 'translateY(-1px)'; }}
          onMouseLeave={(e) => { e.currentTarget.style.boxShadow = '0 4px 14px rgba(37, 99, 235, 0.35), 0 1px 3px rgba(37, 99, 235, 0.2)'; e.currentTarget.style.transform = 'translateY(0)'; }}
        >
          <MessageSquarePlus size={18} />
          {!collapsed && <span>Cuộc trò chuyện mới</span>}
        </button>
      </div>

      {/* Chat History List */}
      <div className="flex-1 min-h-0 overflow-y-auto px-2 scrollbar-thin">
        {!collapsed && (
          <div className="space-y-1 py-2">
            {Object.entries(groupedChats).map(([group, chats]) => (
              <div key={group} className="mb-3">
                <div
                  className="px-3 py-2 text-xs uppercase tracking-wider"
                  style={{ color: '#94A3B8', fontWeight: 600, fontSize: '11px', letterSpacing: '0.08em' }}
                >
                  {group}
                </div>
                <div className="space-y-0.5">
                  {chats.map((chat) => {
                    const isActive = activeChatId === chat.id;
                    return (
                      <div
                        key={chat.id}
                        className="group flex items-start rounded-xl transition-all duration-200 relative"
                        style={{
                          background: isActive
                            ? 'linear-gradient(135deg, rgba(37, 99, 235, 0.08) 0%, rgba(37, 99, 235, 0.04) 100%)'
                            : 'transparent',
                          borderLeft: isActive ? '3px solid #2563EB' : '3px solid transparent',
                        }}
                        onMouseEnter={(e) => { if (!isActive) e.currentTarget.style.background = 'rgba(0, 0, 0, 0.02)'; }}
                        onMouseLeave={(e) => { if (!isActive) e.currentTarget.style.background = 'transparent'; }}
                      >
                        <button
                          onClick={() => onSelectChat(chat.id)}
                          className="flex min-w-0 flex-1 items-start gap-2.5 px-3 py-2.5 text-left"
                          title={chat.title}
                        >
                          <MessageSquare size={15} className="mt-0.5 flex-shrink-0" color={isActive ? '#2563EB' : '#94A3B8'} />
                          <div className="flex-1 min-w-0">
                            <div
                              className="truncate"
                              style={{
                                fontSize: '13.5px',
                                color: isActive ? '#1E40AF' : '#334155',
                                fontWeight: isActive ? 600 : 400,
                              }}
                            >
                              {chat.title}
                            </div>
                            <div style={{ fontSize: '11px', color: '#94A3B8', marginTop: '2px' }}>{chat.timestamp}</div>
                          </div>
                        </button>
                        <button
                          onClick={(event) => { event.stopPropagation(); onDeleteChat(chat.id); }}
                          className="mr-2 mt-2.5 flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-lg opacity-0 transition-all duration-200 group-hover:opacity-100 focus:opacity-100"
                          style={{ background: 'rgba(239, 68, 68, 0.08)' }}
                          title="Xóa đoạn chat"
                          aria-label={`Xóa ${chat.title}`}
                          onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(239, 68, 68, 0.15)'; }}
                          onMouseLeave={(e) => { e.currentTarget.style.background = 'rgba(239, 68, 68, 0.08)'; }}
                        >
                          <Trash2 size={13} color="#EF4444" />
                        </button>
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
            {chatHistory.length === 0 && (
              <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
                <div
                  className="mb-4 w-14 h-14 rounded-2xl flex items-center justify-center"
                  style={{ background: 'rgba(37, 99, 235, 0.06)' }}
                >
                  <MessageSquare size={24} color="#94A3B8" />
                </div>
                <p style={{ fontSize: '13px', color: '#94A3B8', lineHeight: 1.6 }}>
                  Chưa có lịch sử.<br />Bắt đầu cuộc trò chuyện mới!
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* User section */}
      <div
        className="p-3 flex-shrink-0"
        style={{
          background: 'linear-gradient(180deg, rgba(241, 245, 249, 0) 0%, rgba(241, 245, 249, 0.8) 100%)',
          borderTop: '1px solid rgba(0, 0, 0, 0.04)',
        }}
      >
        {!collapsed ? (
          <div
            className="flex items-center gap-3 rounded-xl px-3 py-2.5"
            style={{
              background: '#FFFFFF',
              boxShadow: '0 1px 4px rgba(0, 0, 0, 0.04), 0 0 1px rgba(0, 0, 0, 0.06)',
            }}
          >
            <Avatar className="w-9 h-9 rounded-xl overflow-hidden flex items-center justify-center flex-shrink-0"
              style={{ background: 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)' }}>
              <AvatarFallback className="text-white font-semibold" style={{ fontSize: '13px' }}>
                {(user.full_name || user.username).charAt(0).toUpperCase()}
              </AvatarFallback>
            </Avatar>
            <div className="flex-1 min-w-0">
              <div className="truncate" style={{ fontSize: '13.5px', fontWeight: 600, color: '#0F172A' }}>
                {user.full_name || user.username}
              </div>
              <div style={{ fontSize: '11px', color: '#94A3B8' }}>Thành viên</div>
            </div>
            <div className="flex gap-1">
              <button
                className="p-1.5 rounded-lg transition-all duration-200"
                onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(0,0,0,0.04)'; }}
                onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
              >
                <Settings size={16} color="#94A3B8" />
              </button>
              <button
                onClick={onLogout}
                className="p-1.5 rounded-lg transition-all duration-200"
                onMouseEnter={(e) => { e.currentTarget.style.background = 'rgba(239,68,68,0.06)'; }}
                onMouseLeave={(e) => { e.currentTarget.style.background = 'transparent'; }}
              >
                <LogOut size={16} color="#94A3B8" />
              </button>
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-2">
            <Avatar className="w-9 h-9 rounded-xl overflow-hidden flex items-center justify-center"
              style={{ background: 'linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)' }}>
              <AvatarFallback className="text-white font-semibold" style={{ fontSize: '13px' }}>
                {(user.full_name || user.username).charAt(0).toUpperCase()}
              </AvatarFallback>
            </Avatar>
          </div>
        )}
      </div>
    </div>
  );
}
