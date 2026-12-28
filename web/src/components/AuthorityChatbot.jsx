import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Bot, X, Send, Sparkles, ArrowRight } from 'lucide-react';
import { fetchChatSuggestions, getChatWebSocketUrl, sendChatMessage } from '../services/api';

export default function AuthorityChatbot({
  activeTab,
  selectedComplaintId,
  onAction,
  onLiveEvent,
}) {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [wsConnected, setWsConnected] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      sender: 'bot',
      text: 'Namaste Officer! I am Nagar Sahayak (Real-Time Authority Copilot). Ask me for live KPIs, critical queues, department workload, or update statuses directly (e.g. "Mark #13 in progress").',
      suggestions: ['Show overview', 'Show critical queue', 'Show department workload', 'List officers'],
      action: null,
      secondary_action: null,
    },
  ]);

  const scrollRef = useRef(null);
  const wsRef = useRef(null);
  const reconnectRef = useRef(null);
  const openRef = useRef(open);

  useEffect(() => {
    openRef.current = open;
    if (open) {
      setUnreadCount(0);
    }
  }, [open]);

  const applyChatResponse = useCallback((messageId, res) => {
    setMessages((prev) => {
      const msgObj = {
        id: messageId,
        sender: 'bot',
        text: res.reply,
        suggestions: res.suggestions || [],
        action: res.action || null,
        secondary_action: res.secondary_action || null,
      };
      const idx = prev.findIndex((m) => m.id === messageId);
      if (idx >= 0) {
        const next = [...prev];
        next[idx] = msgObj;
        return next;
      }
      return [...prev, msgObj];
    });
    setLoading(false);
    setIsTyping(false);

    if (res.data?.refresh && onLiveEvent) {
      onLiveEvent();
    }
  }, [onLiveEvent]);

  const connectSocket = useCallback(async () => {
    const wsUrl = await getChatWebSocketUrl();
    if (!wsUrl) return;
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) return;

    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setWsConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const frame = JSON.parse(event.data);
          if (frame.type === 'connected') {
            if (Array.isArray(frame.suggestions) && frame.suggestions.length > 0) {
              setMessages((prev) =>
                prev.map((m, idx) => (idx === 0 ? { ...m, suggestions: frame.suggestions } : m))
              );
            }
          } else if (frame.type === 'typing') {
            setIsTyping(Boolean(frame.is_typing));
          } else if (frame.type === 'stream_chunk') {
            const msgId = frame.message_id;
            const partial = frame.partial_text || '';
            setMessages((prev) => {
              const idx = prev.findIndex((m) => m.id === msgId);
              if (idx >= 0) {
                const next = [...prev];
                next[idx] = { ...next[idx], text: partial };
                return next;
              }
              return [...prev, { id: msgId, sender: 'bot', text: partial, suggestions: [], action: null }];
            });
          } else if (frame.type === 'chat_response' && frame.payload) {
            applyChatResponse(frame.message_id || `b_${Date.now()}`, frame.payload);
          } else if (frame.type === 'live_event') {
            setMessages((prev) => [
              ...prev,
              {
                id: `evt_${Date.now()}`,
                sender: 'bot',
                text: frame.message,
                action: frame.action || null,
                isLiveEvent: true,
                suggestions: [],
              },
            ]);
            if (!openRef.current) {
              setUnreadCount((c) => c + 1);
            }
            if (onLiveEvent) {
              onLiveEvent();
            }
          }
        } catch {
          // Ignore malformed frames
        }
      };

      ws.onclose = () => {
        setWsConnected(false);
        setIsTyping(false);
        setLoading(false);
        if (reconnectRef.current) clearTimeout(reconnectRef.current);
        reconnectRef.current = setTimeout(() => {
          connectSocket();
        }, 4000);
      };

      ws.onerror = () => {
        setWsConnected(false);
      };
    } catch {
      setWsConnected(false);
    }
  }, [applyChatResponse, onLiveEvent]);

  useEffect(() => {
    connectSocket();
    fetchChatSuggestions().then((chips) => {
      if (chips.length > 0) {
        setMessages((prev) =>
          prev.map((m, idx) => (idx === 0 ? { ...m, suggestions: chips } : m))
        );
      }
    });
    return () => {
      if (reconnectRef.current) clearTimeout(reconnectRef.current);
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connectSocket]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading, isTyping]);

  const handleSend = async (rawText) => {
    const text = (rawText ?? input).trim();
    if (!text || loading) return;

    setMessages((prev) => [
      ...prev,
      { id: `u_${Date.now()}`, sender: 'user', text },
    ]);
    setInput('');
    setLoading(true);

    const contextPayload = {
      current_screen: activeTab,
      complaint_id: selectedComplaintId || undefined,
    };

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      try {
        wsRef.current.send(
          JSON.stringify({
            type: 'message',
            message: text,
            context: contextPayload,
          })
        );
        return;
      } catch {
        // Fallback to REST
      }
    }

    try {
      const res = await sendChatMessage(text, contextPayload);
      applyChatResponse(`b_${Date.now()}`, res);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err_${Date.now()}`,
          sender: 'bot',
          text: err.response?.data?.detail || err.message || 'Unable to reach backend /api/v1/chat.',
          suggestions: ['Show overview'],
          action: null,
        },
      ]);
      setLoading(false);
      setIsTyping(false);
    }
  };

  return (
    <div style={{ position: 'fixed', bottom: '24px', right: '24px', zIndex: 950 }}>
      {open && (
        <div
          style={{
            width: '390px',
            maxWidth: 'calc(100vw - 32px)',
            height: '540px',
            background: '#111827',
            border: '1px solid #374151',
            borderRadius: '18px',
            boxShadow: '0 24px 48px rgba(0, 0, 0, 0.55)',
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden',
            marginBottom: '12px',
          }}
        >
          {/* Header */}
          <div
            style={{
              padding: '14px 16px',
              background: '#0f172a',
              borderBottom: '1px solid #1f2937',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div
                style={{
                  width: '36px',
                  height: '36px',
                  borderRadius: '10px',
                  background: '#059669',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: '#fff',
                }}
              >
                <Bot size={20} />
              </div>
              <div>
                <div style={{ fontSize: '14px', fontWeight: '800', color: '#f9fafb' }}>
                  Nagar Sahayak Copilot
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '11px', color: wsConnected ? '#10b981' : '#f59e0b', fontWeight: '600' }}>
                  <span style={{ width: '7px', height: '7px', borderRadius: '50%', background: wsConnected ? '#10b981' : '#f59e0b', display: 'inline-block' }} />
                  <span>{wsConnected ? 'Real-Time WebSocket Live' : 'Auto-Sync REST Mode'}</span>
                </div>
              </div>
            </div>
            <button
              onClick={() => setOpen(false)}
              style={{
                background: '#1f2937',
                border: '1px solid #374151',
                color: '#9ca3af',
                borderRadius: '8px',
                padding: '6px',
                cursor: 'pointer',
              }}
              aria-label="Close Copilot"
            >
              <X size={16} />
            </button>
          </div>

          {/* Messages */}
          <div
            ref={scrollRef}
            style={{
              flex: 1,
              padding: '14px',
              overflowY: 'auto',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px',
            }}
          >
            {messages.map((msg) => {
              const isUser = msg.sender === 'user';
              return (
                <div
                  key={msg.id}
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: isUser ? 'flex-end' : 'flex-start',
                  }}
                >
                  <div
                    style={{
                      maxWidth: '88%',
                      padding: '10px 13px',
                      borderRadius: '14px',
                      fontSize: '13px',
                      lineHeight: '1.45',
                      whiteSpace: 'pre-line',
                      background: isUser ? '#059669' : msg.isLiveEvent ? 'rgba(16, 185, 129, 0.14)' : '#1f2937',
                      color: isUser ? '#ffffff' : '#e5e7eb',
                      border: isUser ? 'none' : msg.isLiveEvent ? '1px solid #10b981' : '1px solid #374151',
                    }}
                  >
                    {msg.isLiveEvent && (
                      <div style={{ fontSize: '10px', fontWeight: '800', color: '#34d399', marginBottom: '4px' }}>
                        LIVE SYSTEM EVENT
                      </div>
                    )}
                    {msg.text}
                  </div>

                  {!isUser && msg.action && (
                    <button
                      onClick={() => onAction && onAction(msg.action)}
                      style={{
                        marginTop: '6px',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '6px',
                        padding: '6px 12px',
                        borderRadius: '8px',
                        background: '#4f46e5',
                        border: 'none',
                        color: '#ffffff',
                        fontSize: '12px',
                        fontWeight: '700',
                        cursor: 'pointer',
                      }}
                    >
                      <span>{msg.action.label}</span>
                      <ArrowRight size={14} />
                    </button>
                  )}

                  {!isUser && msg.suggestions?.length > 0 && (
                    <div
                      style={{
                        display: 'flex',
                        flexWrap: 'wrap',
                        gap: '6px',
                        marginTop: '6px',
                      }}
                    >
                      {msg.suggestions.map((chip, idx) => (
                        <button
                          key={`${msg.id}_s_${idx}`}
                          onClick={() => handleSend(chip)}
                          style={{
                            background: 'rgba(16, 185, 129, 0.12)',
                            border: '1px solid rgba(16, 185, 129, 0.35)',
                            color: '#34d399',
                            borderRadius: '12px',
                            padding: '4px 10px',
                            fontSize: '11px',
                            fontWeight: '600',
                            cursor: 'pointer',
                          }}
                        >
                          {chip}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}

            {(loading || isTyping) && (
              <div style={{ fontSize: '12px', color: '#9ca3af', fontStyle: 'italic' }}>
                Nagar Sahayak is streaming live...
              </div>
            )}
          </div>

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            style={{
              padding: '12px',
              background: '#0f172a',
              borderTop: '1px solid #1f2937',
              display: 'flex',
              gap: '8px',
            }}
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask queue, #ID, workload, or Mark #4 resolved..."
              style={{
                flex: 1,
                background: '#1f2937',
                border: '1px solid #374151',
                color: '#f9fafb',
                borderRadius: '10px',
                padding: '9px 12px',
                fontSize: '13px',
                outline: 'none',
              }}
            />
            <button
              type="submit"
              disabled={!input.trim() || loading}
              style={{
                background: '#059669',
                color: '#ffffff',
                border: 'none',
                borderRadius: '10px',
                padding: '0 14px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                opacity: !input.trim() || loading ? 0.5 : 1,
              }}
            >
              <Send size={16} />
            </button>
          </form>
        </div>
      )}

      {/* Floating Toggle Button */}
      <button
        onClick={() => setOpen((prev) => !prev)}
        style={{
          position: 'relative',
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          padding: '12px 18px',
          borderRadius: '999px',
          background: 'linear-gradient(135deg, #059669 0%, #047857 100%)',
          color: '#ffffff',
          border: '1px solid rgba(255,255,255,0.2)',
          boxShadow: '0 10px 25px rgba(5, 150, 105, 0.45)',
          fontWeight: '700',
          fontSize: '13px',
          cursor: 'pointer',
        }}
      >
        <Sparkles size={18} />
        <span>{open ? 'Close Copilot' : 'Ask Nagar Sahayak'}</span>
        {!open && unreadCount > 0 && (
          <span
            style={{
              background: '#ef4444',
              color: '#fff',
              borderRadius: '999px',
              padding: '2px 7px',
              fontSize: '11px',
              fontWeight: '800',
            }}
          >
            {unreadCount}
          </span>
        )}
      </button>
    </div>
  );
}
