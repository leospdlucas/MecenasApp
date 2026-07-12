import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../ui/card';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Eye, Upload, PlusCircle } from 'lucide-react';
import DemoUpload from '../DemoUpload';

const FILE_TYPE_ICONS = {
  pdf: { icon: '📄', class: 'bg-red-100 dark:bg-red-900 text-red-600 dark:text-red-300' },
  image: { icon: '🖼️', class: 'bg-blue-100 dark:bg-blue-900 text-blue-600 dark:text-blue-300' },
  audio: { icon: '🎵', class: 'bg-green-100 dark:bg-green-900 text-green-600 dark:text-green-300' },
  video: { icon: '🎬', class: 'bg-verde-100 dark:bg-verde-900 text-verde-600 dark:text-verde-300' },
};

const DemoItem = ({ demo, onView }) => {
  const cfg = FILE_TYPE_ICONS[demo.file_type] || { icon: '📁', class: 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300' };
  return (
    <div className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-900 rounded-lg">
      <div className="flex items-center space-x-3">
        <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${cfg.class}`}>
          {cfg.icon}
        </div>
        <div>
          <p className="font-medium text-sm truncate max-w-[200px]">{demo.file_name}</p>
          <div className="flex items-center space-x-2 text-xs text-gray-500 dark:text-gray-400">
            <span>{demo.file_type}</span>
            <span>•</span>
            <span>{(demo.file_size / 1024 / 1024).toFixed(2)} MB</span>
            <span>•</span>
            <Badge variant={demo.is_public ? 'default' : 'secondary'} className="text-xs">
              {demo.is_public ? 'Público' : 'Privado'}
            </Badge>
          </div>
        </div>
      </div>
      <div className="flex space-x-2">
        <Button variant="ghost" size="sm" onClick={onView}>
          <Eye className="w-4 h-4" />
        </Button>
      </div>
    </div>
  );
};

export const AuthorDemosTab = ({ works, demos, selectedWorkId, setSelectedWorkId, onUploadComplete }) => {
  const navigate = useNavigate();

  if (works.length === 0) {
    return (
      <Card data-testid="author-demos-empty">
        <CardContent className="py-12 text-center">
          <Upload className="w-16 h-16 mx-auto mb-4 text-gray-300" />
          <p className="text-gray-500 dark:text-gray-400 text-lg">Nenhuma obra para adicionar demos</p>
          <p className="text-gray-400 text-sm mt-2">Crie uma obra primeiro</p>
          <Button onClick={() => navigate('/create-work')} className="mt-4">
            <PlusCircle className="w-4 h-4 mr-2" />
            Criar Obra
          </Button>
        </CardContent>
      </Card>
    );
  }

  const workDemos = selectedWorkId ? (demos[selectedWorkId] || []) : [];

  return (
    <div data-testid="author-demos-tab">
      {works.length > 1 && (
        <div className="flex flex-wrap gap-2 mb-4">
          {works.map((work) => (
            <Button
              key={work.id}
              variant={selectedWorkId === work.id ? 'default' : 'outline'}
              size="sm"
              onClick={() => setSelectedWorkId(work.id)}
            >
              {work.titulo}
            </Button>
          ))}
        </div>
      )}

      {selectedWorkId && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <DemoUpload workId={selectedWorkId} onUploadComplete={onUploadComplete} />

          <Card>
            <CardHeader>
              <CardTitle>Demos Enviados</CardTitle>
              <CardDescription>{workDemos.length} demo(s) para esta obra</CardDescription>
            </CardHeader>
            <CardContent>
              {workDemos.length > 0 ? (
                <div className="space-y-3">
                  {workDemos.map((demo) => (
                    <DemoItem key={demo.id} demo={demo} onView={() => navigate(`/works/${selectedWorkId}`)} />
                  ))}
                </div>
              ) : (
                <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                  <Upload className="w-12 h-12 mx-auto mb-2 text-gray-300" />
                  <p>Nenhum demo enviado para esta obra</p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};
