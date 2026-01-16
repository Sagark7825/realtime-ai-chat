import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Card } from '../components/ui/card';
import { ScrollArea } from '../components/ui/scroll-area';
import { Avatar, AvatarFallback } from '../components/ui/avatar';
import { MessageCircle, Send, Moon, Sun, User, Sparkles } from 'lucide-react';
import { useTheme } from '../components/ThemeProvider';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;
const WS_URL = `${BACKEND_URL.replace('https://', 'wss://').replace('http://', 'ws://')}/api/ws/chat`;

const ChatPage = () => {
  const [username, setUsername] = useState('');
  const [isUsernameSet, setIsUsernameSet] = useState(false);
  const [messages, setMessages] = useState([]);
  const [messageInput, setMessageInput] = useState('');
  const [socket, setSocket] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const messagesEndRef = useRef(null);
  const { theme, setTheme } = useTheme();

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    // Load chat history
    const loadMessages = async () => {
      try {
        const response = await axios.get(`${API}/messages`);
        setMessages(response.data);
      } catch (error) {
        console.error('Error loading messages:', error);
      }
    };

    loadMessages();
  }, []);

  useEffect(() => {
    if (!isUsernameSet) return;

    // Connect to WebSocket
    const ws = new WebSocket(WS_URL);

    ws.onopen = () => {
      setIsConnected(true);
      toast.success('Connected to chat');
    };

    ws.onclose = () => {
      setIsConnected(false);
      toast.error('Disconnected from chat');
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      toast.error('Connection error');
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setMessages((prev) => [...prev, data]);
    };

    setSocket(ws);

    return () => {
      ws.close();
    };
  }, [isUsernameSet]);

  const handleSetUsername = (e) => {
    e.preventDefault();
    if (username.trim()) {
      setIsUsernameSet(true);
      toast.success(`Welcome, ${username}!`);
    }
  };

  const handleSendMessage = (e) => {
    e.preventDefault();
    if (messageInput.trim() && socket && socket.readyState === WebSocket.OPEN) {
      const messageData = {
        username,
        text: messageInput.trim(),
      };

      socket.send(JSON.stringify(messageData));
      setMessageInput('');
    }
  };

  const formatTime = (timestamp) => {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
  };

  if (!isUsernameSet) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 dark:from-gray-900 dark:via-gray-800 dark:to-gray-900 p-4">
        <Card className="w-full max-w-md p-8 shadow-xl backdrop-blur-sm bg-white/80 dark:bg-gray-900/80 border-2" data-testid="username-setup-card">
          <div className="flex flex-col items-center space-y-6">
            <div className="w-20 h-20 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
              <MessageCircle className="w-10 h-10 text-white" />
            </div>
            <div className="text-center space-y-2">
              <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
                AI Chat Room
              </h1>
              <p className="text-muted-foreground">Chat with AI in real-time</p>
            </div>
            <form onSubmit={handleSetUsername} className="w-full space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium" htmlFor="username">
                  Enter your name
                </label>
                <Input
                  id="username"
                  data-testid="username-input"
                  type="text"
                  placeholder="Your name..."
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="h-12 text-lg"
                  autoFocus
                />
              </div>
              <Button
                data-testid="start-chat-button"
                type="submit"
                className="w-full h-12 text-lg bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700"
              >
                Start Chatting
              </Button>
            </form>
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 dark:from-gray-900 dark:via-gray-800 dark:to-gray-900" data-testid="chat-page">
      {/* Header */}
      <header className="border-b bg-white/80 dark:bg-gray-900/80 backdrop-blur-md sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
              <MessageCircle className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
                AI Chat Room
              </h1>
              <p className="text-xs text-muted-foreground">
                {isConnected ? (
                  <span className="flex items-center gap-1">
                    <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
                    Connected
                  </span>
                ) : (
                  'Connecting...'
                )}
              </p>
            </div>
          </div>
          <div className="flex items-center space-x-2">
            <div className="px-3 py-1.5 rounded-full bg-blue-100 dark:bg-blue-900/30 text-sm font-medium text-blue-700 dark:text-blue-300">
              {username}
            </div>
            <Button
              data-testid="theme-toggle-button"
              variant="ghost"
              size="icon"
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
              className="rounded-full"
            >
              {theme === 'dark' ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </Button>
          </div>
        </div>
      </header>

      {/* Chat Messages */}
      <div className="max-w-5xl mx-auto px-4 py-6">
        <Card className="shadow-xl backdrop-blur-sm bg-white/80 dark:bg-gray-900/80 border-2" data-testid="chat-messages-container">
          <ScrollArea className="h-[calc(100vh-280px)] p-6">
            <div className="space-y-4">
              {messages.length === 0 ? (
                <div className="flex flex-col items-center justify-center h-full py-12 text-center">
                  <Sparkles className="w-12 h-12 text-purple-500 mb-4" />
                  <p className="text-lg font-medium text-muted-foreground">
                    No messages yet
                  </p>
                  <p className="text-sm text-muted-foreground mt-2">
                    Start a conversation with the AI!
                  </p>
                </div>
              ) : (
                messages.map((msg, index) => (
                  <div
                    key={msg.id || index}
                    data-testid={msg.isAI ? 'ai-message' : 'user-message'}
                    className={`flex items-start space-x-3 animate-slide-up ${
                      msg.isAI ? 'flex-row' : 'flex-row-reverse space-x-reverse'
                    }`}
                  >
                    <Avatar className={`w-10 h-10 ${
                      msg.isAI
                        ? 'bg-gradient-to-br from-purple-500 to-pink-500'
                        : 'bg-gradient-to-br from-blue-500 to-cyan-500'
                    }`}>
                      <AvatarFallback className="text-white font-semibold">
                        {msg.isAI ? <Sparkles className="w-5 h-5" /> : <User className="w-5 h-5" />}
                      </AvatarFallback>
                    </Avatar>
                    <div
                      className={`flex flex-col max-w-[70%] ${
                        msg.isAI ? 'items-start' : 'items-end'
                      }`}
                    >
                      <div className="flex items-center space-x-2 mb-1">
                        <span className="text-xs font-medium text-muted-foreground">
                          {msg.username}
                        </span>
                        <span className="text-xs text-muted-foreground">
                          {formatTime(msg.timestamp)}
                        </span>
                      </div>
                      <div
                        className={`px-4 py-3 rounded-2xl shadow-sm ${
                          msg.isAI
                            ? 'bg-gradient-to-br from-purple-100 to-pink-100 dark:from-purple-900/30 dark:to-pink-900/30 text-gray-900 dark:text-gray-100 rounded-tl-none'
                            : 'bg-gradient-to-br from-blue-600 to-purple-600 text-white rounded-tr-none'
                        }`}
                      >
                        <p className="text-sm leading-relaxed break-words">{msg.text}</p>
                      </div>
                    </div>
                  </div>
                ))
              )}
              <div ref={messagesEndRef} />
            </div>
          </ScrollArea>

          {/* Message Input */}
          <div className="border-t p-4 bg-white/50 dark:bg-gray-900/50">
            <form onSubmit={handleSendMessage} className="flex space-x-2">
              <Input
                data-testid="message-input"
                type="text"
                placeholder="Type your message..."
                value={messageInput}
                onChange={(e) => setMessageInput(e.target.value)}
                className="flex-1 h-12"
                disabled={!isConnected}
              />
              <Button
                data-testid="send-message-button"
                type="submit"
                disabled={!messageInput.trim() || !isConnected}
                className="h-12 px-6 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700"
              >
                <Send className="w-5 h-5" />
              </Button>
            </form>
          </div>
        </Card>
      </div>
    </div>
  );
};

export default ChatPage;