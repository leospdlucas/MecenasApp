import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Badge } from '../components/ui/badge';
import { Checkbox } from '../components/ui/checkbox';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { 
  Shield, CheckCircle, Clock, XCircle, ArrowLeft, 
  User, Building2, FileText, AlertCircle 
} from 'lucide-react';
import { toast } from 'sonner';
import { kycAPI } from '../api/mecenas';

const KYCVerification = () => {
  const navigate = useNavigate();
  const { user, loading: authLoading } = useAuth();
  const [kycStatus, setKycStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [documentType, setDocumentType] = useState('cpf');
  
  // Form fields
  const [fullName, setFullName] = useState('');
  const [cpf, setCpf] = useState('');
  const [cnpj, setCnpj] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [birthDate, setBirthDate] = useState('');
  const [phone, setPhone] = useState('');
  const [address, setAddress] = useState('');
  const [termsAccepted, setTermsAccepted] = useState(false);
  const [privacyAccepted, setPrivacyAccepted] = useState(false);

  useEffect(() => {
    if (user) loadKYCStatus();
  }, [user]);

  const loadKYCStatus = async () => {
    try {
      const response = await kycAPI.getStatus();
      setKycStatus(response.data);
    } catch (error) {
      console.error('Error loading KYC status:', error);
    } finally {
      setLoading(false);
    }
  };

  const formatCPF = (value) => {
    const digits = value.replace(/\D/g, '');
    return digits
      .replace(/(\d{3})(\d)/, '$1.$2')
      .replace(/(\d{3})(\d)/, '$1.$2')
      .replace(/(\d{3})(\d{1,2})/, '$1-$2')
      .replace(/(-\d{2})\d+?$/, '$1');
  };

  const formatCNPJ = (value) => {
    const digits = value.replace(/\D/g, '');
    return digits
      .replace(/(\d{2})(\d)/, '$1.$2')
      .replace(/(\d{3})(\d)/, '$1.$2')
      .replace(/(\d{3})(\d)/, '$1/$2')
      .replace(/(\d{4})(\d)/, '$1-$2')
      .replace(/(-\d{2})\d+?$/, '$1');
  };

  const formatPhone = (value) => {
    const digits = value.replace(/\D/g, '');
    return digits
      .replace(/(\d{2})(\d)/, '($1) $2')
      .replace(/(\d{5})(\d)/, '$1-$2')
      .replace(/(-\d{4})\d+?$/, '$1');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!termsAccepted || !privacyAccepted) {
      toast.error('Você precisa aceitar os termos e a política de privacidade');
      return;
    }

    if (documentType === 'cpf' && !cpf) {
      toast.error('CPF é obrigatório');
      return;
    }

    if (documentType === 'cnpj' && (!cnpj || !companyName)) {
      toast.error('CNPJ e Razão Social são obrigatórios');
      return;
    }

    setSubmitting(true);
    try {
      const data = {
        full_name: fullName,
        cpf: documentType === 'cpf' ? cpf.replace(/\D/g, '') : null,
        cnpj: documentType === 'cnpj' ? cnpj.replace(/\D/g, '') : null,
        company_name: documentType === 'cnpj' ? companyName : null,
        birth_date: birthDate || null,
        phone: phone.replace(/\D/g, '') || null,
        address: address || null,
        terms_accepted: termsAccepted,
        privacy_accepted: privacyAccepted
      };

      await kycAPI.submit(data);
      toast.success('Dados enviados para verificação!');
      await loadKYCStatus();
    } catch (error) {
      console.error('Error submitting KYC:', error);
      toast.error(error.response?.data?.detail || 'Erro ao enviar dados');
    } finally {
      setSubmitting(false);
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'approved':
        return (
          <Badge className="bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-200">
            <CheckCircle className="w-4 h-4 mr-1" />
            Verificado
          </Badge>
        );
      case 'rejected':
        return (
          <Badge className="bg-red-100 dark:bg-red-900 text-red-700 dark:text-red-200">
            <XCircle className="w-4 h-4 mr-1" />
            Rejeitado
          </Badge>
        );
      default:
        return (
          <Badge className="bg-yellow-100 dark:bg-yellow-900 text-yellow-700 dark:text-yellow-200">
            <Clock className="w-4 h-4 mr-1" />
            Pendente
          </Badge>
        );
    }
  };

  if (authLoading || loading) {
    return (
      <div className="max-w-2xl mx-auto flex justify-center py-20">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-verde-600"></div>
      </div>
    );
  }

  if (!user) return null;

  // If already verified or pending
  if (kycStatus?.kyc_status === 'approved') {
    return (
      <div className="max-w-2xl mx-auto space-y-6">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>

        <Card className="border-green-200 bg-green-50 dark:bg-green-950">
          <CardHeader>
            <div className="flex items-center space-x-3">
              <CheckCircle className="w-12 h-12 text-green-600 dark:text-green-300" />
              <div>
                <CardTitle className="text-green-700 dark:text-green-200">Identidade Verificada</CardTitle>
                <CardDescription className="text-green-600 dark:text-green-300">
                  Sua conta foi verificada com sucesso
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-2 text-sm text-green-700 dark:text-green-200">
              {kycStatus.cpf_provided && <p>✓ CPF verificado</p>}
              {kycStatus.cnpj_provided && <p>✓ CNPJ verificado</p>}
              {kycStatus.terms_accepted && <p>✓ Termos aceitos</p>}
              {kycStatus.kyc_verified_at && (
                <p>Verificado em: {new Date(kycStatus.kyc_verified_at).toLocaleDateString('pt-BR')}</p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (kycStatus?.kyc_status === 'pending' && (kycStatus?.cpf_provided || kycStatus?.cnpj_provided)) {
    return (
      <div className="max-w-2xl mx-auto space-y-6">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>

        <Card className="border-yellow-200 bg-yellow-50 dark:bg-yellow-950">
          <CardHeader>
            <div className="flex items-center space-x-3">
              <Clock className="w-12 h-12 text-yellow-600 dark:text-yellow-300" />
              <div>
                <CardTitle className="text-yellow-700 dark:text-yellow-200">Verificação em Análise</CardTitle>
                <CardDescription className="text-yellow-600 dark:text-yellow-300">
                  Seus dados estão sendo verificados pela nossa equipe
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-yellow-700 dark:text-yellow-200">
              O processo de verificação pode levar até 24 horas úteis. 
              Você receberá uma notificação quando a análise for concluída.
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (kycStatus?.kyc_status === 'rejected') {
    return (
      <div className="max-w-2xl mx-auto space-y-6">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>

        <Card className="border-red-200 bg-red-50 dark:bg-red-950">
          <CardHeader>
            <div className="flex items-center space-x-3">
              <XCircle className="w-12 h-12 text-red-600 dark:text-red-300" />
              <div>
                <CardTitle className="text-red-700 dark:text-red-200">Verificação Rejeitada</CardTitle>
                <CardDescription className="text-red-600 dark:text-red-300">
                  Não foi possível verificar sua identidade
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {kycStatus.kyc_rejection_reason && (
              <div className="p-3 bg-red-100 dark:bg-red-900 rounded-lg">
                <p className="text-sm font-medium text-red-700 dark:text-red-200">Motivo:</p>
                <p className="text-sm text-red-600 dark:text-red-300">{kycStatus.kyc_rejection_reason}</p>
              </div>
            )}
            <Button onClick={() => setKycStatus({ ...kycStatus, kyc_status: null })}>
              Tentar Novamente
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="flex items-center space-x-4">
        <Button variant="ghost" onClick={() => navigate(-1)}>
          <ArrowLeft className="w-4 h-4 mr-2" />
          Voltar
        </Button>
        <div>
          <h1 className="text-3xl font-bold flex items-center">
            <Shield className="w-8 h-8 mr-2 text-verde-600 dark:text-verde-300" />
            Verificação de Identidade
          </h1>
          <p className="text-gray-600 dark:text-gray-300">Complete seu cadastro para desbloquear recursos</p>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Por que verificar?</CardTitle>
          <CardDescription>
            A verificação de identidade é necessária para:
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="space-y-2 text-sm text-gray-600 dark:text-gray-300">
            <li className="flex items-center">
              <CheckCircle className="w-4 h-4 mr-2 text-green-500" />
              Receber pagamentos de campanhas
            </li>
            <li className="flex items-center">
              <CheckCircle className="w-4 h-4 mr-2 text-green-500" />
              Criar campanhas acima de R$ 10.000
            </li>
            <li className="flex items-center">
              <CheckCircle className="w-4 h-4 mr-2 text-green-500" />
              Acessar recursos de parceiros corporativos
            </li>
            <li className="flex items-center">
              <CheckCircle className="w-4 h-4 mr-2 text-green-500" />
              Obter selo de verificação no perfil
            </li>
          </ul>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Dados para Verificação</CardTitle>
          {getStatusBadge(kycStatus?.kyc_status)}
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            <Tabs value={documentType} onValueChange={setDocumentType}>
              <TabsList className="grid w-full grid-cols-2">
                <TabsTrigger value="cpf">
                  <User className="w-4 h-4 mr-2" />
                  Pessoa Física
                </TabsTrigger>
                <TabsTrigger value="cnpj">
                  <Building2 className="w-4 h-4 mr-2" />
                  Pessoa Jurídica
                </TabsTrigger>
              </TabsList>

              <TabsContent value="cpf" className="space-y-4 mt-4">
                <div className="space-y-2">
                  <Label htmlFor="fullName">Nome Completo *</Label>
                  <Input
                    id="fullName"
                    placeholder="Seu nome completo"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="cpf">CPF *</Label>
                  <Input
                    id="cpf"
                    placeholder="000.000.000-00"
                    value={cpf}
                    onChange={(e) => setCpf(formatCPF(e.target.value))}
                    maxLength={14}
                    required
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="birthDate">Data de Nascimento</Label>
                  <Input
                    id="birthDate"
                    type="date"
                    value={birthDate}
                    onChange={(e) => setBirthDate(e.target.value)}
                  />
                </div>
              </TabsContent>

              <TabsContent value="cnpj" className="space-y-4 mt-4">
                <div className="space-y-2">
                  <Label htmlFor="companyName">Razão Social *</Label>
                  <Input
                    id="companyName"
                    placeholder="Nome da empresa"
                    value={companyName}
                    onChange={(e) => setCompanyName(e.target.value)}
                    required={documentType === 'cnpj'}
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="cnpj">CNPJ *</Label>
                  <Input
                    id="cnpj"
                    placeholder="00.000.000/0000-00"
                    value={cnpj}
                    onChange={(e) => setCnpj(formatCNPJ(e.target.value))}
                    maxLength={18}
                    required={documentType === 'cnpj'}
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="fullNameCnpj">Nome do Representante Legal *</Label>
                  <Input
                    id="fullNameCnpj"
                    placeholder="Nome completo do representante"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                </div>
              </TabsContent>
            </Tabs>

            <div className="space-y-2">
              <Label htmlFor="phone">Telefone</Label>
              <Input
                id="phone"
                placeholder="(00) 00000-0000"
                value={phone}
                onChange={(e) => setPhone(formatPhone(e.target.value))}
                maxLength={15}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="address">Endereço</Label>
              <Input
                id="address"
                placeholder="Cidade, Estado"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
              />
            </div>

            <div className="space-y-4 pt-4 border-t">
              <div className="flex items-start space-x-3">
                <Checkbox
                  id="terms"
                  checked={termsAccepted}
                  onCheckedChange={setTermsAccepted}
                />
                <div className="grid gap-1.5 leading-none">
                  <label htmlFor="terms" className="text-sm font-medium cursor-pointer">
                    Aceito os Termos de Uso *
                  </label>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    Li e concordo com os termos de uso da plataforma
                  </p>
                </div>
              </div>

              <div className="flex items-start space-x-3">
                <Checkbox
                  id="privacy"
                  checked={privacyAccepted}
                  onCheckedChange={setPrivacyAccepted}
                />
                <div className="grid gap-1.5 leading-none">
                  <label htmlFor="privacy" className="text-sm font-medium cursor-pointer">
                    Aceito a Política de Privacidade *
                  </label>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    Li e concordo com a política de privacidade
                  </p>
                </div>
              </div>
            </div>

            <div className="flex items-center p-4 bg-blue-50 dark:bg-blue-950 rounded-lg">
              <AlertCircle className="w-5 h-5 text-blue-600 dark:text-blue-300 mr-3 flex-shrink-0" />
              <p className="text-sm text-blue-700 dark:text-blue-200">
                Seus dados são protegidos e utilizados apenas para verificação de identidade,
                conforme a LGPD (Lei Geral de Proteção de Dados).
              </p>
            </div>

            <Button 
              type="submit" 
              disabled={submitting}
              className="w-full bg-gradient-to-r from-verde-700 to-verde-600"
            >
              {submitting ? 'Enviando...' : 'Enviar para Verificação'}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
};

export default KYCVerification;
