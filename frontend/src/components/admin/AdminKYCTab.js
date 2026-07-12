import React from 'react';
import { Card, CardContent } from '../ui/card';
import { Button } from '../ui/button';
import { CheckCircle, XCircle } from 'lucide-react';

export const AdminKYCTab = ({ pendingKYC, onApprove, onReject }) => {
  if (pendingKYC.length === 0) {
    return (
      <Card data-testid="admin-kyc-empty">
        <CardContent className="py-12 text-center">
          <CheckCircle className="w-16 h-16 mx-auto mb-4 text-green-500" />
          <p className="text-gray-500 dark:text-gray-400 text-lg">Nenhum KYC pendente</p>
          <p className="text-gray-400 text-sm mt-2">Todos os KYCs foram revisados</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="grid gap-4" data-testid="admin-kyc-tab">
      {pendingKYC.map((u) => (
        <Card key={u.id}>
          <CardContent className="py-4">
            <div className="flex justify-between items-start">
              <div className="space-y-2">
                <p className="font-medium">{u.email}</p>
                <div className="text-sm text-gray-500 dark:text-gray-400 space-y-1">
                  <p>Nome: {u.full_name || '-'}</p>
                  <p>CPF: {u.cpf || '-'}</p>
                  <p>CNPJ: {u.cnpj || '-'}</p>
                  <p>Razão Social: {u.company_name || '-'}</p>
                </div>
              </div>
              <div className="flex space-x-2">
                <Button
                  variant="outline"
                  className="text-green-600 dark:text-green-300 border-green-600"
                  onClick={() => onApprove(u)}
                  data-testid={`kyc-approve-${u.id}`}
                >
                  <CheckCircle className="w-4 h-4 mr-2" />
                  Aprovar
                </Button>
                <Button
                  variant="outline"
                  className="text-red-600 dark:text-red-300 border-red-600"
                  onClick={() => onReject(u)}
                  data-testid={`kyc-reject-${u.id}`}
                >
                  <XCircle className="w-4 h-4 mr-2" />
                  Rejeitar
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
};
