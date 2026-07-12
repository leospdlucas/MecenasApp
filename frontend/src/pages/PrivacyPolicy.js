import React from 'react';
import { Link } from 'react-router-dom';

const S = ({ n, title, children }) => (
  <section className="space-y-2">
    <h2 className="text-lg font-semibold text-verde-800 dark:text-verde-100">{n}. {title}</h2>
    <div className="text-gray-700 dark:text-gray-200 leading-relaxed space-y-2">{children}</div>
  </section>
);

const PrivacyPolicy = () => (
  <div className="max-w-3xl mx-auto space-y-8 py-8" data-testid="privacy-page">
    <div>
      <h1 className="text-3xl font-bold text-verde-800 dark:text-verde-100">Política de privacidade</h1>
      <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">Versão 1.0 (pré-produção) — última atualização: julho de 2026</p>
    </div>

    <S n="1" title="Quais dados coletamos">
      <ul className="list-disc pl-5 space-y-1">
        <li><strong>Cadastro</strong>: e-mail, senha (armazenada apenas como hash irreversível) e papel escolhido.</li>
        <li><strong>Perfil</strong>: nome, biografia, foto, links sociais — o que você mesmo preencher.</li>
        <li><strong>Verificação (KYC)</strong>: para criadores que recebem recursos — nome completo, CPF/CNPJ, telefone e endereço.</li>
        <li><strong>Transações</strong>: valores, datas e método das doações e patronagens (os dados do cartão ficam apenas com o processador de pagamento).</li>
        <li><strong>Uso</strong>: registros técnicos de acesso (IP, data/hora) para segurança e prevenção a fraudes.</li>
      </ul>
    </S>

    <S n="2" title="Para que usamos">
      <p>
        Operar a plataforma (contas, campanhas, pagamentos, estornos), enviar e-mails
        transacionais (confirmação, redefinição de senha, notificações), cumprir obrigações
        legais e fiscais, e proteger a comunidade contra fraude e abuso. Não vendemos seus dados.
      </p>
    </S>

    <S n="3" title="Com quem compartilhamos">
      <p>
        Apenas com operadores necessários ao serviço: processadores de pagamento (Stripe e
        Asaas), serviço de envio de e-mails (Resend) e infraestrutura de hospedagem (Render,
        Vercel e Neon). Cada um recebe somente o mínimo necessário à sua função.
      </p>
    </S>

    <S n="4" title="Seus direitos (LGPD, art. 18)">
      <p>
        Você pode, a qualquer momento e sem custo: <strong>acessar e exportar</strong> todos os
        seus dados (botão &quot;Baixar meus dados&quot; na página Minha conta),
        <strong> corrigir</strong> informações do perfil, e <strong>excluir sua conta</strong>
        (botão na mesma página). Também pode contatar-nos para os demais direitos previstos na
        lei, como informação sobre compartilhamento e revogação de consentimentos.
      </p>
    </S>

    <S n="5" title="Retenção e exclusão">
      <p>
        Ao excluir a conta, seus dados pessoais são anonimizados imediatamente — perfil, e-mail e
        documentos deixam de existir. Registros financeiros (doações e pagamentos) são retidos de
        forma anonimizada pelo prazo exigido pela legislação fiscal, e depois descartados.
      </p>
    </S>

    <S n="6" title="Segurança">
      <p>
        Senhas guardadas com hash BCrypt; links de confirmação e redefinição armazenados apenas
        como hash e de uso único; tráfego 100% criptografado (HTTPS); limites de tentativas
        contra força bruta; CPF/CNPJ nunca aparecem em logs.
      </p>
    </S>

    <S n="7" title="Cookies e armazenamento local">
      <p>
        Não usamos cookies de rastreamento nem publicidade. Guardamos no armazenamento local do
        seu navegador apenas os tokens de sessão (para manter você conectado) e preferências de
        indicação de campanhas.
      </p>
    </S>

    <S n="8" title="Contato do controlador">
      <p>
        Mecenas — <a href="mailto:mecenasapp@gmail.com" className="text-blue-800 dark:text-blue-200 underline">mecenasapp@gmail.com</a>.
        Veja também os <Link to="/termos" className="text-blue-800 dark:text-blue-200 underline">Termos de uso</Link>.
      </p>
      <p className="text-sm text-gray-500 dark:text-gray-400">
        Versão de pré-produção; será revisada por assessoria jurídica antes do lançamento oficial.
      </p>
    </S>
  </div>
);

export default PrivacyPolicy;
