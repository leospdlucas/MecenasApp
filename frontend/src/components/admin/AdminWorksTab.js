import React from 'react';
import { Card, CardContent } from '../ui/card';
import { Button } from '../ui/button';
import { Badge } from '../ui/badge';
import { Eye } from 'lucide-react';

export const AdminWorksTab = ({ works, onSelectWork }) => (
  <div className="space-y-4" data-testid="admin-works-tab">
    <Card>
      <CardContent className="p-0">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-50 dark:bg-gray-900">
              <tr>
                <th className="px-4 py-3 text-left text-sm font-medium text-gray-500 dark:text-gray-400">Título</th>
                <th className="px-4 py-3 text-left text-sm font-medium text-gray-500 dark:text-gray-400">Autor</th>
                <th className="px-4 py-3 text-left text-sm font-medium text-gray-500 dark:text-gray-400">Categoria</th>
                <th className="px-4 py-3 text-left text-sm font-medium text-gray-500 dark:text-gray-400">Status</th>
                <th className="px-4 py-3 text-left text-sm font-medium text-gray-500 dark:text-gray-400">Ações</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {works.map((work) => (
                <tr key={work.id} className="hover:bg-gray-50 dark:hover:bg-gray-800">
                  <td className="px-4 py-3">
                    <p className="font-medium">{work.titulo}</p>
                  </td>
                  <td className="px-4 py-3">
                    <p className="text-sm">{work.author?.email || '-'}</p>
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant="outline">{work.categoria}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant={work.status === 'ACTIVE' ? 'default' : 'secondary'}>
                      {work.status}
                    </Badge>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex space-x-2">
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => onSelectWork(work)}
                        data-testid={`work-action-${work.id}`}
                      >
                        <Eye className="w-4 h-4" />
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  </div>
);
