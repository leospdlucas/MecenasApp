import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Download, Eye, Lock, Clock } from 'lucide-react';
import { toast } from 'sonner';
import axios from 'axios';

const DemoViewer = ({ demoId, demo }) => {
  const [loading, setLoading] = useState(false);
  const [accessUrl, setAccessUrl] = useState(null);

  const API_BASE = process.env.REACT_APP_BACKEND_URL;

  // Get auth headers
  const getAuthHeaders = () => {
    const token = localStorage.getItem('mecenas_access_token');
    const headers = {};
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    return headers;
  };

  useEffect(() => {
    if (demo?.is_public) {
      setAccessUrl(`${API_BASE}/api/demos/${demoId}/access`);
    }
  }, [demo, demoId]);

  const requestAccess = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`${API_BASE}/api/demos/${demoId}/access`, {
        responseType: 'blob',
        headers: getAuthHeaders()
      });
      
      const url = window.URL.createObjectURL(new Blob([response.data]));
      setAccessUrl(url);
      toast.success('Demo carregado!');
    } catch (error) {
      console.error('Access error:', error);
      if (error.response?.status === 403) {
        toast.error('Você não tem permissão para acessar este demo');
      } else if (error.response?.status === 401) {
        toast.error('Faça login para acessar');
      } else {
        toast.error('Erro ao acessar demo');
      }
    } finally {
      setLoading(false);
    }
  };

  const renderViewer = () => {
    if (!demo) return null;

    const watermark = (
      <div className="absolute bottom-4 right-4 bg-black/50 text-white text-xs px-3 py-1 rounded backdrop-blur-sm pointer-events-none">
        ID: {demo.id?.substring(0, 8)} • {new Date().toLocaleString('pt-BR')}
      </div>
    );

    switch (demo.file_type) {
      case 'pdf':
        return (
          <div className="relative w-full h-[600px]" style={{ userSelect: 'none' }} onContextMenu={(e) => e.preventDefault()}>
            <iframe
              src={accessUrl}
              className="w-full h-full border-0"
              title="PDF Viewer"
            />
            {watermark}
          </div>
        );

      case 'image':
        return (
          <div className="relative" style={{ userSelect: 'none' }} onContextMenu={(e) => e.preventDefault()}>
            <img
              src={accessUrl}
              alt={demo.file_name}
              className="w-full h-auto max-h-[600px] object-contain"
              draggable={false}
            />
            {watermark}
          </div>
        );

      case 'audio':
        return (
          <div className="relative" style={{ userSelect: 'none' }} onContextMenu={(e) => e.preventDefault()}>
            <audio
              controls
              className="w-full"
              controlsList="nodownload"
            >
              <source src={accessUrl} type={demo.mime_type} />
              Seu navegador não suporta áudio.
            </audio>
            {watermark}
          </div>
        );

      case 'video':
        return (
          <div className="relative" style={{ userSelect: 'none' }} onContextMenu={(e) => e.preventDefault()}>
            <video
              controls
              className="w-full max-h-[600px]"
              controlsList="nodownload"
            >
              <source src={accessUrl} type={demo.mime_type} />
              Seu navegador não suporta vídeo.
            </video>
            {watermark}
          </div>
        );

      case 'text':
        return (
          <div className="relative" style={{ userSelect: 'none' }} onContextMenu={(e) => e.preventDefault()}>
            <iframe
              src={accessUrl}
              className="w-full h-[600px] border border-gray-200 dark:border-gray-700 rounded p-4"
              title="Text Viewer"
            />
            {watermark}
          </div>
        );

      default:
        return (
          <div className="text-center py-8">
            <p className="text-gray-500 dark:text-gray-400">Tipo de arquivo não suportado para visualização</p>
            <Button onClick={() => window.open(accessUrl)} className="mt-4">
              <Download className="w-4 h-4 mr-2" />
              Download
            </Button>
          </div>
        );
    }
  };

  if (!demo) {
    return (
      <Card>
        <CardContent className="py-12 text-center">
          <p className="text-gray-500 dark:text-gray-400">Demo não encontrado</p>
        </CardContent>
      </Card>
    );
  }

  if (!accessUrl && !demo.is_public) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            <Lock className="w-5 h-5" />
            <span>Demo Privado</span>
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-gray-600 dark:text-gray-300">
            Este demo é privado. Solicite acesso ao autor para visualizar.
          </p>
          {demo.access_expires_at && (
            <div className="flex items-center space-x-2 text-sm text-gray-500 dark:text-gray-400">
              <Clock className="w-4 h-4" />
              <span>Acesso expira em: {new Date(demo.access_expires_at).toLocaleDateString('pt-BR')}</span>
            </div>
          )}
          <Button onClick={requestAccess} disabled={loading} className="w-full">
            <Eye className="w-4 h-4 mr-2" />
            {loading ? 'Carregando...' : 'Solicitar Acesso'}
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex justify-between items-center">
          <CardTitle>{demo.file_name}</CardTitle>
          <div className="flex items-center space-x-2 text-sm text-gray-500 dark:text-gray-400">
            {demo.is_public ? (
              <span className="px-2 py-1 bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-200 rounded">Público</span>
            ) : (
              <span className="px-2 py-1 bg-orange-100 dark:bg-orange-900 text-orange-700 dark:text-orange-200 rounded">Privado</span>
            )}
          </div>
        </div>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
          </div>
        ) : (
          renderViewer()
        )}
        <div className="mt-4 text-xs text-gray-500 dark:text-gray-400 text-center">
          ⚠️ Protegido por marca d'água • Download desabilitado • Clique direito desabilitado
        </div>
      </CardContent>
    </Card>
  );
};

export default DemoViewer;
