import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  View,
  Text,
  Modal,
  StyleSheet,
  TouchableOpacity,
  TextInput,
  ScrollView,
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import * as Location from 'expo-location';
import { Ionicons, MaterialCommunityIcons } from '@expo/vector-icons';
import { COLORS } from '../constants/colors';
import { chatService, getAuthToken } from '../api/client';
import { ChatAction, ChatMessage, ChatResponse } from '../types';

interface ChatbotModalProps {
  visible: boolean;
  onClose: () => void;
  user: any;
  currentScreen?: string;
  onNavigateAction: (action: ChatAction) => void;
  onLiveEventCountChange?: (count: number) => void;
}

const DEFAULT_SUGGESTIONS = [
  'Show my complaints',
  'Check nearby issues',
  'There is a deep pothole near FC Road',
  'How is priority score calculated?',
];

export const ChatbotModal: React.FC<ChatbotModalProps> = ({
  visible,
  onClose,
  user,
  currentScreen,
  onNavigateAction,
  onLiveEventCountChange,
}) => {
  const scrollRef = useRef<ScrollView | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const visibleRef = useRef(visible);

  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [wsConnected, setWsConnected] = useState(false);
  const [pendingDraft, setPendingDraft] = useState<Record<string, any> | null>(null);
  const [unreadLiveCount, setUnreadLiveCount] = useState(0);
  const [coords, setCoords] = useState<{ latitude: number; longitude: number } | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      sender: 'bot',
      text: `Namaste ${user?.full_name?.split(' ')[0] || 'Citizen'}! I'm Nagar Sahayak, your real-time civic assistant. Ask me for complaint status, file or withdraw issues right here, or scan nearby defects.`,
      suggestions: DEFAULT_SUGGESTIONS,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ]);

  useEffect(() => {
    visibleRef.current = visible;
    if (visible) {
      setUnreadLiveCount(0);
      onLiveEventCountChange?.(0);
    }
  }, [visible, onLiveEventCountChange]);

  const applyBotResponse = useCallback((messageId: string, res: ChatResponse) => {
    if (res.data?.clear_pending_draft) {
      setPendingDraft(null);
    } else if (res.data?.pending_draft) {
      setPendingDraft(res.data.pending_draft);
    }

    const botMsg: ChatMessage = {
      id: messageId,
      sender: 'bot',
      text: res.reply,
      suggestions: res.suggestions,
      action: res.action,
      secondaryAction: res.secondary_action,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => {
      const idx = prev.findIndex((m) => m.id === messageId);
      if (idx >= 0) {
        const next = [...prev];
        next[idx] = botMsg;
        return next;
      }
      return [...prev, botMsg];
    });
    setSending(false);
    setIsTyping(false);
  }, []);

  const connectWebSocket = useCallback(() => {
    const token = getAuthToken();
    const wsUrl = chatService.getWebSocketUrl();
    if (!token || !wsUrl) return;

    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      return;
    }

    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setWsConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'connected') {
            if (Array.isArray(data.suggestions) && data.suggestions.length > 0) {
              setMessages((prev) =>
                prev.map((m, idx) => (idx === 0 ? { ...m, suggestions: data.suggestions } : m))
              );
            }
          } else if (data.type === 'typing') {
            setIsTyping(Boolean(data.is_typing));
          } else if (data.type === 'stream_chunk') {
            const msgId = data.message_id;
            const partial = data.partial_text || '';
            setMessages((prev) => {
              const idx = prev.findIndex((m) => m.id === msgId);
              if (idx >= 0) {
                const next = [...prev];
                next[idx] = { ...next[idx], text: partial };
                return next;
              }
              return [
                ...prev,
                {
                  id: msgId,
                  sender: 'bot',
                  text: partial,
                  timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
                },
              ];
            });
          } else if (data.type === 'chat_response' && data.payload) {
            applyBotResponse(data.message_id || `b_${Date.now()}`, data.payload);
          } else if (data.type === 'live_event') {
            const liveMsg: ChatMessage = {
              id: `evt_${Date.now()}`,
              sender: 'bot',
              text: data.message,
              action: data.action || null,
              isLiveEvent: true,
              timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            };
            setMessages((prev) => [...prev, liveMsg]);
            if (!visibleRef.current) {
              setUnreadLiveCount((c) => {
                const updated = c + 1;
                onLiveEventCountChange?.(updated);
                return updated;
              });
            }
          }
        } catch {
          // Ignore malformed WS frames
        }
      };

      ws.onclose = () => {
        setWsConnected(false);
        setIsTyping(false);
        setSending(false);
        if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
        reconnectTimerRef.current = setTimeout(() => {
          connectWebSocket();
        }, 4000);
      };

      ws.onerror = () => {
        setWsConnected(false);
      };
    } catch {
      setWsConnected(false);
    }
  }, [applyBotResponse, onLiveEventCountChange]);

  useEffect(() => {
    connectWebSocket();
    return () => {
      if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connectWebSocket]);

  useEffect(() => {
    if (!visible) return;
    if (!wsConnected) {
      connectWebSocket();
    }

    (async () => {
      try {
        const perm = await Location.requestForegroundPermissionsAsync();
        if (perm.status === 'granted') {
          const lastKnown = await Location.getLastKnownPositionAsync();
          if (lastKnown) {
            setCoords({ latitude: lastKnown.coords.latitude, longitude: lastKnown.coords.longitude });
          }
          const loc = await Location.getCurrentPositionAsync({
            accuracy: Location.Accuracy.Balanced,
          });
          setCoords({ latitude: loc.coords.latitude, longitude: loc.coords.longitude });
        }
      } catch {
        // Location is optional context; backend also falls back cleanly to live city issues.
      }
    })();
  }, [visible, wsConnected, connectWebSocket]);

  const sendText = async (rawText: string, overrideDraft?: Record<string, any> | null) => {
    const trimmed = rawText.trim();
    if (!trimmed || sending) return;

    const userMsg: ChatMessage = {
      id: `u_${Date.now()}`,
      sender: 'user',
      text: trimmed,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setSending(true);
    setTimeout(() => scrollRef.current?.scrollToEnd({ animated: true }), 80);

    const contextPayload = {
      current_screen: currentScreen,
      latitude: coords?.latitude,
      longitude: coords?.longitude,
      pending_draft: overrideDraft !== undefined ? overrideDraft : pendingDraft,
    };

    // Prefer real-time WebSocket when connected
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      try {
        wsRef.current.send(
          JSON.stringify({
            type: 'message',
            message: trimmed,
            context: contextPayload,
          })
        );
        return;
      } catch {
        // Fall through to REST fallback
      }
    }

    try {
      const res = await chatService.sendMessage(trimmed, contextPayload);
      applyBotResponse(`b_${Date.now()}`, res);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err_${Date.now()}`,
          sender: 'bot',
          text: err?.message || 'Unable to reach Nagar Sahayak right now. Please check your server connection.',
          suggestions: ['Show my complaints', 'How is priority score calculated?'],
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
      setSending(false);
      setIsTyping(false);
    } finally {
      setTimeout(() => scrollRef.current?.scrollToEnd({ animated: true }), 100);
    }
  };

  const handleActionPress = (action: ChatAction) => {
    if (action.type === 'CONFIRM_SUBMIT') {
      const draftToSubmit = action.params?.draft || pendingDraft;
      sendText('Confirm & submit', draftToSubmit);
      return;
    }
    onNavigateAction(action);
    if (action.type === 'NAVIGATE') {
      onClose();
    }
  };

  return (
    <Modal visible={visible} animationType="slide" transparent onRequestClose={onClose}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={styles.overlay}
      >
        <View style={styles.sheet}>
          {/* Header */}
          <View style={styles.header}>
            <View style={styles.headerLeft}>
              <View style={styles.botBadge}>
                <MaterialCommunityIcons name="robot-happy-outline" size={22} color="#FFFFFF" />
              </View>
              <View>
                <Text style={styles.headerTitle}>Nagar Sahayak</Text>
                <View style={styles.statusRow}>
                  <View style={[styles.statusDot, { backgroundColor: wsConnected ? '#10B981' : '#F59E0B' }]} />
                  <Text style={styles.headerSub}>
                    {wsConnected ? 'Real-Time Live Connected' : 'Auto-Sync Mode'}
                    {unreadLiveCount > 0 ? ` • ${unreadLiveCount} new` : ''}
                  </Text>
                </View>
              </View>
            </View>
            <TouchableOpacity onPress={onClose} style={styles.closeBtn}>
              <Ionicons name="close" size={22} color={COLORS.dark} />
            </TouchableOpacity>
          </View>

          {/* Messages */}
          <ScrollView
            ref={scrollRef}
            style={styles.messagesScroll}
            contentContainerStyle={styles.messagesContent}
            onContentSizeChange={() => scrollRef.current?.scrollToEnd({ animated: true })}
          >
            {messages.map((msg) => {
              const isUser = msg.sender === 'user';
              return (
                <View
                  key={msg.id}
                  style={[styles.msgWrapper, isUser ? styles.msgWrapperUser : styles.msgWrapperBot]}
                >
                  <View
                    style={[
                      styles.bubble,
                      isUser ? styles.bubbleUser : msg.isLiveEvent ? styles.bubbleLive : styles.bubbleBot,
                    ]}
                  >
                    {msg.isLiveEvent && (
                      <Text style={styles.liveTag}>REAL-TIME NOTIFICATION</Text>
                    )}
                    <Text style={[styles.msgText, isUser ? styles.msgTextUser : styles.msgTextBot]}>
                      {msg.text}
                    </Text>
                    <Text style={[styles.timeText, isUser ? styles.timeTextUser : styles.timeTextBot]}>
                      {msg.timestamp}
                    </Text>
                  </View>

                  {!isUser && (msg.action || msg.secondaryAction) && (
                    <View style={styles.actionsRow}>
                      {msg.secondaryAction && (
                        <TouchableOpacity
                          style={[styles.actionBtn, { backgroundColor: COLORS.primary }]}
                          onPress={() => handleActionPress(msg.secondaryAction!)}
                        >
                          <Ionicons name="checkmark-circle" size={16} color="#FFFFFF" />
                          <Text style={styles.actionBtnText}>{msg.secondaryAction.label}</Text>
                        </TouchableOpacity>
                      )}
                      {msg.action && (
                        <TouchableOpacity
                          style={styles.actionBtn}
                          onPress={() => handleActionPress(msg.action!)}
                        >
                          <Ionicons name="arrow-forward-circle" size={16} color="#FFFFFF" />
                          <Text style={styles.actionBtnText}>{msg.action.label}</Text>
                        </TouchableOpacity>
                      )}
                    </View>
                  )}

                  {!isUser && msg.suggestions && msg.suggestions.length > 0 && (
                    <View style={styles.chipsWrap}>
                      {msg.suggestions.map((chip, idx) => (
                        <TouchableOpacity
                          key={`${msg.id}_chip_${idx}`}
                          style={styles.chip}
                          onPress={() => sendText(chip)}
                        >
                          <Text style={styles.chipText}>{chip}</Text>
                        </TouchableOpacity>
                      ))}
                    </View>
                  )}
                </View>
              );
            })}

            {(sending || isTyping) && (
              <View style={styles.typingRow}>
                <ActivityIndicator size="small" color={COLORS.primary} />
                <Text style={styles.typingText}>Nagar Sahayak is typing...</Text>
              </View>
            )}
          </ScrollView>

          {/* Composer */}
          <View style={styles.composer}>
            <TextInput
              style={styles.input}
              placeholder="Ask status, file/withdraw, nearby scan..."
              placeholderTextColor={COLORS.textMuted}
              value={input}
              onChangeText={setInput}
              onSubmitEditing={() => sendText(input)}
              returnKeyType="send"
            />
            <TouchableOpacity
              style={[styles.sendBtn, (!input.trim() || sending) && styles.sendBtnDisabled]}
              disabled={!input.trim() || sending}
              onPress={() => sendText(input)}
            >
              <Ionicons name="send" size={18} color="#FFFFFF" />
            </TouchableOpacity>
          </View>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
};

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    justifyContent: 'flex-end',
  },
  sheet: {
    height: '86%',
    backgroundColor: COLORS.background,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    overflow: 'hidden',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: COLORS.surface,
    paddingHorizontal: 18,
    paddingVertical: 14,
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
  },
  headerLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  botBadge: {
    width: 40,
    height: 40,
    borderRadius: 14,
    backgroundColor: COLORS.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerTitle: {
    fontSize: 16,
    fontWeight: '800',
    color: COLORS.dark,
  },
  statusRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    marginTop: 2,
  },
  statusDot: {
    width: 7,
    height: 7,
    borderRadius: 4,
  },
  headerSub: {
    fontSize: 11,
    fontWeight: '600',
    color: COLORS.primary,
  },
  closeBtn: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: '#F1F5F9',
    alignItems: 'center',
    justifyContent: 'center',
  },
  messagesScroll: {
    flex: 1,
  },
  messagesContent: {
    padding: 16,
    paddingBottom: 24,
    gap: 12,
  },
  msgWrapper: {
    maxWidth: '88%',
  },
  msgWrapperUser: {
    alignSelf: 'flex-end',
    alignItems: 'flex-end',
  },
  msgWrapperBot: {
    alignSelf: 'flex-start',
    alignItems: 'flex-start',
  },
  bubble: {
    borderRadius: 16,
    paddingHorizontal: 14,
    paddingVertical: 10,
  },
  bubbleUser: {
    backgroundColor: COLORS.primary,
    borderBottomRightRadius: 4,
  },
  bubbleBot: {
    backgroundColor: COLORS.surface,
    borderWidth: 1,
    borderColor: COLORS.border,
    borderBottomLeftRadius: 4,
  },
  bubbleLive: {
    backgroundColor: '#ECFDF5',
    borderWidth: 1.5,
    borderColor: '#10B981',
    borderBottomLeftRadius: 4,
  },
  liveTag: {
    fontSize: 10,
    fontWeight: '800',
    color: '#047857',
    marginBottom: 4,
    letterSpacing: 0.4,
  },
  msgText: {
    fontSize: 14,
    lineHeight: 20,
  },
  msgTextUser: {
    color: '#FFFFFF',
    fontWeight: '500',
  },
  msgTextBot: {
    color: COLORS.textPrimary,
  },
  timeText: {
    fontSize: 10,
    marginTop: 4,
  },
  timeTextUser: {
    color: 'rgba(255,255,255,0.75)',
    textAlign: 'right',
  },
  timeTextBot: {
    color: COLORS.textMuted,
  },
  actionsRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginTop: 8,
  },
  actionBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: COLORS.aiAccent,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 10,
  },
  actionBtnText: {
    color: '#FFFFFF',
    fontSize: 12,
    fontWeight: '700',
  },
  chipsWrap: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
    marginTop: 8,
  },
  chip: {
    backgroundColor: '#ECFDF5',
    borderWidth: 1,
    borderColor: '#A7F3D0',
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 14,
  },
  chipText: {
    fontSize: 12,
    color: COLORS.primaryDark,
    fontWeight: '600',
  },
  typingRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingVertical: 4,
  },
  typingText: {
    fontSize: 12,
    color: COLORS.textSecondary,
    fontStyle: 'italic',
  },
  composer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: COLORS.surface,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
  },
  input: {
    flex: 1,
    backgroundColor: '#F1F5F9',
    borderRadius: 22,
    paddingHorizontal: 16,
    paddingVertical: 10,
    fontSize: 14,
    color: COLORS.dark,
  },
  sendBtn: {
    width: 42,
    height: 42,
    borderRadius: 21,
    backgroundColor: COLORS.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sendBtnDisabled: {
    opacity: 0.45,
  },
});
