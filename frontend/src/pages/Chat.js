import React, { useState, useEffect, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Avatar, AvatarFallback } from '../components/ui/avatar';
import { Badge } from '../components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '../components/ui/dialog';
import { MessageCircle, Send, ArrowLeft, User, Clock, Plus, Search } from 'lucide-react';
import { toast } from 'sonner';
import { chatAPI } from '../api/mecenas';
import api from '../api/mecenas';

const Chat = () => {
  const { userId } = useParams();
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();
  const [conversations, setConversations] = useState([]);
  const [messages, setMessages] = useState([]);
  const [newMessage, setNewMessage] = useState('');
  const [selectedUser, setSelectedUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [showNewChatDialog, setShowNewChatDialog] = useState(false);
  const [searchEmail, setSearchEmail] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (user) loadConversations();
  }, [user]);

  useEffect(() => {
    if (userId) {
      loadMessages(userId);
    }
  }, [userId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadConversations = async () => {
    try {
      const response = await chatAPI.getConversations();
      setConversations(response.data || []);
    } catch (error) {
      console.error('Erro ao carregar conversas:', error);
      toast.error('Erro ao carregar conversas');
    } finally {
      setLoading(false);
    }
  };

  const loadMessages = async (otherUserId) => {
    try {
      const response = await chatAPI.getMessages(otherUserId);
      setMessages(response.data || []);
      const conv = conversations.find(c => c.user_id === otherUserId);
      if (conv) {
        setSelectedUser(conv);
      }
    } catch (error) {
      console.error('Erro ao carregar mensagens:', error);
      toast.error('Erro ao carregar mensagens');
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!newMessage.trim() || !selectedUser) return;

    setSending(true);
    try {
      await chatAPI.sendMessage(selectedUser.user_email, newMessage.trim());
      setNewMessage('');
      await loadMessages(selectedUser.user_id);
      toast.success('Mensagem enviada!');
    } catch (error) {
      console.error('Erro ao enviar mensagem:', error);
      toast.error('Erro ao enviar mensagem');
    } finally {
      setSending(false);
    }
  };

  const selectConversation = (conv) => {
    setSelectedUser(conv);
    navigate(`/chat/${conv.user_id}`);
  };

  const formatTime = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('pt-BR');
  };

  const getInitials = (email) => {
    return email?.substring(0, 2).toUpperCase() || 'U';
  };

  const handleSearchUsers = async () => {
    if (!searchEmail.trim()) return;
    
    setSearching(true);
    try {
      // Buscar autores que correspondem ao email
      const response = await api.get(`/search/authors?q=${encodeURIComponent(searchEmail)}&limit=10`);
      setSearchResults(response.data.authors || []);
    } catch (error) {
      console.error('Erro ao buscar usuários:', error);
      toast.error('Erro ao buscar usuários');
    } finally {
      setSearching(false);
    }
  };

  const startConversation = async (targetUser) => {
    const userEmail = targetUser.email || `${targetUser.name}@mecenas.app`;
    try {
      // Enviar uma mensagem inicial
      await chatAPI.sendMessage(userEmail, 'Olá! Gostaria de conversar com você.');
      toast.success('Conversa iniciada!');
      setShowNewChatDialog(false);
      setSearchEmail('');
      setSearchResults([]);
      // Recarregar conversas
      await loadConversations();
    } catch (error) {
      console.error('Erro ao iniciar conversa:', error);
      toast.error('Erro ao iniciar conversa');
    }
  };

  // Show loading while auth is checking
  if (authLoading) {
    return (
      <div className="max-w-6xl mx-auto flex justify-center py-20">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  if (!user) return null;

  return (
    <div className="max-w-6xl mx-auto">
      <div className="flex items-center space-x-4 mb-6">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>
        <h1 className="text-2xl font-bold">Mensagens</h1>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 h-[calc(100vh-200px)]">
        {/* Conversations List */}
        <Card className="md:col-span-1 overflow-hidden">
          <CardHeader className="border-b">
            <div className="flex justify-between items-center">
              <CardTitle className="text-lg flex items-center">
                <MessageCircle className="w-5 h-5 mr-2" />
                Conversas
              </CardTitle>
              <Dialog open={showNewChatDialog} onOpenChange={setShowNewChatDialog}>
                <DialogTrigger asChild>
                  <Button size="sm" variant="outline">
                    <Plus className="w-4 h-4" />
                  </Button>
                </DialogTrigger>
                <DialogContent>
                  <DialogHeader>
                    <DialogTitle>Nova Conversa</DialogTitle>
                  </DialogHeader>
                  <div className="space-y-4 py-4">
                    <div className="flex space-x-2">
                      <Input
                        placeholder="Buscar por nome ou email..."
                        value={searchEmail}
                        onChange={(e) => setSearchEmail(e.target.value)}
                        onKeyPress={(e) => e.key === 'Enter' && handleSearchUsers()}
                      />
                      <Button onClick={handleSearchUsers} disabled={searching}>
                        <Search className="w-4 h-4" />
                      </Button>
                    </div>
                    
                    {searching ? (
                      <div className="text-center py-4">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-verde-600 mx-auto"></div>
                      </div>
                    ) : searchResults.length > 0 ? (
                      <div className="space-y-2 max-h-64 overflow-y-auto">
                        {searchResults.map((result) => (
                          <div
                            key={result.id}
                            className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-900 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 cursor-pointer"
                            onClick={() => startConversation(result)}
                          >
                            <div className="flex items-center space-x-3">
                              <Avatar>
                                <AvatarFallback className="bg-verde-100 dark:bg-verde-900 text-verde-600 dark:text-verde-300">
                                  {getInitials(result.email || result.name)}
                                </AvatarFallback>
                              </Avatar>
                              <div>
                                <p className="font-medium">{result.name || result.email?.split('@')[0]}</p>
                                <p className="text-sm text-gray-500 dark:text-gray-400">{result.email}</p>
                              </div>
                            </div>
                            <Button size="sm">Iniciar</Button>
                          </div>
                        ))}
                      </div>
                    ) : searchEmail && !searching ? (
                      <p className="text-center text-gray-500 dark:text-gray-400 py-4">Nenhum usuário encontrado</p>
                    ) : (
                      <p className="text-center text-gray-500 dark:text-gray-400 py-4">Digite um nome ou email para buscar</p>
                    )}
                  </div>
                </DialogContent>
              </Dialog>
            </div>
          </CardHeader>
          <CardContent className="p-0 overflow-y-auto h-[calc(100%-60px)]">
            {loading ? (
              <div className="flex items-center justify-center py-8">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-verde-600"></div>
              </div>
            ) : conversations.length > 0 ? (
              <div className="divide-y">
                {conversations.map((conv) => (
                  <div
                    key={conv.user_id}
                    onClick={() => selectConversation(conv)}
                    className={`p-4 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors ${
                      selectedUser?.user_id === conv.user_id ? 'bg-verde-50 dark:bg-verde-950 border-l-4 border-verde-600' : ''
                    }`}
                  >
                    <div className="flex items-center space-x-3">
                      <Avatar>
                        <AvatarFallback className="bg-verde-100 dark:bg-verde-900 text-verde-600 dark:text-verde-300">
                          {getInitials(conv.user_email)}
                        </AvatarFallback>
                      </Avatar>
                      <div className="flex-1 min-w-0">
                        <div className="flex justify-between items-center">
                          <p className="font-medium truncate">
                            {conv.user_name || conv.user_email}
                          </p>
                          {conv.unread_count > 0 && (
                            <Badge className="bg-verde-600">{conv.unread_count}</Badge>
                          )}
                        </div>
                        <p className="text-sm text-gray-500 dark:text-gray-400 truncate">{conv.last_message}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                <MessageCircle className="w-12 h-12 mx-auto mb-2 text-gray-300" />
                <p>Nenhuma conversa ainda</p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Messages Area */}
        <Card className="md:col-span-2 flex flex-col overflow-hidden">
          {selectedUser ? (
            <>
              <CardHeader className="border-b py-3">
                <div className="flex items-center space-x-3">
                  <Avatar>
                    <AvatarFallback className="bg-verde-100 dark:bg-verde-900 text-verde-600 dark:text-verde-300">
                      {getInitials(selectedUser.user_email)}
                    </AvatarFallback>
                  </Avatar>
                  <div>
                    <CardTitle className="text-lg">
                      {selectedUser.user_name || selectedUser.user_email}
                    </CardTitle>
                    <p className="text-sm text-gray-500 dark:text-gray-400">{selectedUser.user_email}</p>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.map((msg, index) => {
                  const isOwn = msg.from_user_id !== selectedUser.user_id;
                  const showDate = index === 0 || 
                    formatDate(messages[index - 1]?.created_at) !== formatDate(msg.created_at);
                  
                  return (
                    <React.Fragment key={msg.id}>
                      {showDate && (
                        <div className="text-center">
                          <span className="text-xs text-gray-400 bg-gray-100 dark:bg-gray-800 px-3 py-1 rounded-full">
                            {formatDate(msg.created_at)}
                          </span>
                        </div>
                      )}
                      <div className={`flex ${isOwn ? 'justify-end' : 'justify-start'}`}>
                        <div
                          className={`max-w-[70%] px-4 py-2 rounded-2xl ${
                            isOwn
                              ? 'bg-verde-600 text-white rounded-br-md'
                              : 'bg-gray-100 dark:bg-gray-800 text-gray-800 dark:text-gray-100 rounded-bl-md'
                          }`}
                        >
                          <p className="whitespace-pre-wrap">{msg.message}</p>
                          <p className={`text-xs mt-1 ${isOwn ? 'text-verde-200' : 'text-gray-400'}`}>
                            {formatTime(msg.created_at)}
                          </p>
                        </div>
                      </div>
                    </React.Fragment>
                  );
                })}
                <div ref={messagesEndRef} />
              </CardContent>
              <div className="border-t p-4">
                <form onSubmit={handleSendMessage} className="flex space-x-2">
                  <Input
                    value={newMessage}
                    onChange={(e) => setNewMessage(e.target.value)}
                    placeholder="Digite sua mensagem..."
                    disabled={sending}
                    className="flex-1"
                  />
                  <Button type="submit" disabled={sending || !newMessage.trim()}>
                    <Send className="w-4 h-4" />
                  </Button>
                </form>
              </div>
            </>
          ) : (
            <div className="flex-1 flex items-center justify-center text-gray-500 dark:text-gray-400">
              <div className="text-center">
                <MessageCircle className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                <p className="text-lg">Selecione uma conversa</p>
                <p className="text-sm">ou inicie uma nova conversa</p>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
};

export default Chat;
