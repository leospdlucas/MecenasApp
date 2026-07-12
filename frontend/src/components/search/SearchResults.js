import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardContent } from '../ui/card';
import { Badge } from '../ui/badge';
import { Search, Users } from 'lucide-react';
import FollowButton from '../FollowButton';

const formatCurrency = (value) => new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'BRL',
}).format(value / 100);

const Spinner = () => (
  <div className="flex justify-center py-12">
    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
  </div>
);

const EmptyState = ({ icon: Icon, title, subtitle }) => (
  <Card>
    <CardContent className="py-12 text-center">
      <Icon className="w-16 h-16 mx-auto mb-4 text-gray-300" />
      <p className="text-gray-500 dark:text-gray-400 text-lg">{title}</p>
      {subtitle && <p className="text-gray-400 text-sm mt-2">{subtitle}</p>}
    </CardContent>
  </Card>
);

const WorkCard = ({ work, onClick }) => (
  <Card className="cursor-pointer hover:shadow-lg transition-shadow" onClick={onClick}>
    <CardContent className="pt-6">
      <div className="space-y-3">
        <div className="flex justify-between items-start">
          <div>
            <h3 className="font-semibold text-lg line-clamp-1">{work.titulo}</h3>
            <p className="text-sm text-gray-500 dark:text-gray-400">
              por {work.author?.name || work.author?.email?.split('@')[0] || 'Autor'}
            </p>
          </div>
          <Badge variant="outline">{work.categoria}</Badge>
        </div>
        <p className="text-sm text-gray-600 dark:text-gray-300 line-clamp-2">{work.descricao}</p>
        {work.campaign && (
          <div className="space-y-2 pt-2 border-t">
            <div className="flex justify-between text-sm">
              <span className="text-green-600 dark:text-green-300 font-medium">{formatCurrency(work.campaign.raised_brl || 0)}</span>
              <span className="text-gray-500 dark:text-gray-400">{work.progress}% da meta</span>
            </div>
            <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
              <div className="bg-gradient-to-r from-verde-700 to-verde-600 h-2 rounded-full"
                style={{ width: `${Math.min(work.progress, 100)}%` }} />
            </div>
            <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400">
              <span>{work.donations_count} apoiadores</span>
              <span>Meta: {formatCurrency(work.campaign.meta_brl)}</span>
            </div>
          </div>
        )}
      </div>
    </CardContent>
  </Card>
);

export const SearchWorksResults = ({ works, total, loading, hasActiveFilters, query }) => {
  const navigate = useNavigate();

  if (loading) return <Spinner />;
  if (works.length > 0) {
    return (
      <>
        <p className="text-sm text-gray-500 dark:text-gray-400" data-testid="works-total">{total} resultados encontrados</p>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {works.map((work) => (
            <WorkCard key={work.id} work={work} onClick={() => navigate(`/works/${work.id}`)} />
          ))}
        </div>
      </>
    );
  }
  if (query || hasActiveFilters) {
    return <EmptyState icon={Search} title="Nenhuma obra encontrada" subtitle="Tente ajustar os filtros" />;
  }
  return <EmptyState icon={Search} title="Busque por obras culturais" subtitle="Use os filtros para encontrar projetos" />;
};

export const SearchAuthorsResults = ({ authors, total, loading, query }) => {
  if (loading) return <Spinner />;
  if (authors.length > 0) {
    return (
      <>
        <p className="text-sm text-gray-500 dark:text-gray-400" data-testid="authors-total">{total} autores encontrados</p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {authors.map((author) => (
            <Card key={author.id}>
              <CardContent className="py-4">
                <div className="flex justify-between items-center">
                  <div className="flex items-center space-x-4">
                    <div className="w-12 h-12 rounded-full bg-gradient-to-br from-verde-600 to-verde-400 flex items-center justify-center text-white font-bold text-xl">
                      {(author.name || author.email || 'A')[0].toUpperCase()}
                    </div>
                    <div>
                      <h3 className="font-semibold">{author.name || author.email?.split('@')[0]}</h3>
                      <p className="text-sm text-gray-500 dark:text-gray-400">
                        {author.works_count} obras • {author.followers_count} seguidores
                      </p>
                      <p className="text-sm text-green-600 dark:text-green-300">
                        {formatCurrency(author.total_raised_brl)} arrecadado
                      </p>
                    </div>
                  </div>
                  <FollowButton
                    authorId={author.id}
                    authorName={author.name}
                    followersCount={author.followers_count}
                  />
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </>
    );
  }
  if (query) return <EmptyState icon={Users} title="Nenhum autor encontrado" />;
  return <EmptyState icon={Users} title="Busque por autores" subtitle="Encontre criadores para seguir" />;
};
