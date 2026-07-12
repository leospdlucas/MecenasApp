import React from 'react';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog';
import { Button } from '../ui/button';
import { Label } from '../ui/label';
import { Textarea } from '../ui/textarea';

const ItemSummary = ({ selectedItem }) => {
  if (!selectedItem) return null;
  return (
    <div className="bg-gray-50 dark:bg-gray-900 p-4 rounded-lg">
      {selectedItem.type === 'user' && (
        <>
          <p><strong>Email:</strong> {selectedItem.data.email}</p>
          <p><strong>Roles:</strong> {selectedItem.data.roles?.join(', ')}</p>
          <p><strong>Status:</strong> {selectedItem.data.account_status || 'active'}</p>
        </>
      )}
      {selectedItem.type === 'work' && (
        <>
          <p><strong>Título:</strong> {selectedItem.data.titulo}</p>
          <p><strong>Categoria:</strong> {selectedItem.data.categoria}</p>
          <p><strong>Status:</strong> {selectedItem.data.status}</p>
        </>
      )}
      {selectedItem.type === 'kyc' && (
        <>
          <p><strong>Email:</strong> {selectedItem.data.email}</p>
          <p><strong>Nome:</strong> {selectedItem.data.full_name}</p>
        </>
      )}
    </div>
  );
};

const TITLES = {
  user: 'Moderar Usuário',
  work: 'Moderar Obra',
  kyc_reject: 'Rejeitar KYC',
};

export const AdminModerationDialog = ({
  open,
  onOpenChange,
  selectedItem,
  moderationType,
  moderationReason,
  setModerationReason,
  onModerateUser,
  onModerateWork,
  onReviewKYC,
}) => (
  <Dialog open={open} onOpenChange={onOpenChange}>
    <DialogContent data-testid="admin-moderation-dialog">
      <DialogHeader>
        <DialogTitle>{TITLES[moderationType]}</DialogTitle>
      </DialogHeader>
      <div className="space-y-4 py-4">
        <ItemSummary selectedItem={selectedItem} />

        <div className="space-y-2">
          <Label>Motivo (opcional)</Label>
          <Textarea
            value={moderationReason}
            onChange={(e) => setModerationReason(e.target.value)}
            placeholder="Descreva o motivo da ação..."
            rows={3}
            data-testid="moderation-reason"
          />
        </div>

        {moderationType === 'user' && (
          <div className="flex space-x-2">
            <Button variant="outline" className="flex-1" onClick={() => onModerateUser(selectedItem.data.id, 'activate')}>
              Ativar
            </Button>
            <Button variant="outline" className="flex-1 text-orange-600 dark:text-orange-300" onClick={() => onModerateUser(selectedItem.data.id, 'suspend')}>
              Suspender
            </Button>
            <Button variant="destructive" className="flex-1" onClick={() => onModerateUser(selectedItem.data.id, 'ban')}>
              Banir
            </Button>
          </div>
        )}

        {moderationType === 'work' && (
          <div className="flex space-x-2">
            <Button variant="outline" className="flex-1 text-green-600 dark:text-green-300" onClick={() => onModerateWork(selectedItem.data.id, 'approve')}>
              Aprovar
            </Button>
            <Button variant="outline" className="flex-1 text-orange-600 dark:text-orange-300" onClick={() => onModerateWork(selectedItem.data.id, 'suspend')}>
              Suspender
            </Button>
            <Button variant="destructive" className="flex-1" onClick={() => onModerateWork(selectedItem.data.id, 'reject')}>
              Rejeitar
            </Button>
          </div>
        )}

        {moderationType === 'kyc_reject' && (
          <Button variant="destructive" className="w-full" onClick={() => onReviewKYC(selectedItem.data.id, 'reject')}>
            Confirmar Rejeição
          </Button>
        )}
      </div>
    </DialogContent>
  </Dialog>
);
