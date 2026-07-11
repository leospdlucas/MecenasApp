package com.mecenas.service;

import java.util.Locale;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;

/**
 * E-mails transacionais via Resend (porte de email_service.py, templates identicos).
 * Sem RESEND_API_KEY configurada, apenas loga (modo desenvolvimento).
 */
@Service
public class EmailService {

    private static final Logger log = LoggerFactory.getLogger(EmailService.class);

    private final RestClient http;
    private final String apiKey;
    private final String from;

    public EmailService(RestClient.Builder builder,
                        @Value("${mecenas.email.resend-api-key}") String apiKey,
                        @Value("${mecenas.email.from}") String from) {
        this.http = builder.baseUrl("https://api.resend.com").build();
        this.apiKey = apiKey;
        this.from = from;
    }

    private static String formatBrl(long centavos) {
        return String.format(Locale.US, "R$ %.2f", centavos / 100.0);
    }

    /** Template base dos e-mails (mesmo HTML do Python). */
    static String baseTemplate(String content, String title) {
        return """
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="utf-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1.0">
                    <title>%s</title>
                </head>
                <body style="margin: 0; padding: 0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f3f4f6;">
                    <table width="100%%" cellpadding="0" cellspacing="0" style="background-color: #f3f4f6; padding: 20px;">
                        <tr>
                            <td align="center">
                                <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);">
                                    <tr>
                                        <td style="background: linear-gradient(135deg, #0a5c33 0%%, #17693d 100%%); padding: 30px; text-align: center;">
                                            <h1 style="color: #ffffff; margin: 0; font-size: 28px;">Mecenas</h1>
                                            <p style="color: #e0e7ff; margin: 5px 0 0 0; font-size: 14px;">Plataforma de Apoio Cultural</p>
                                        </td>
                                    </tr>
                                    <tr>
                                        <td style="padding: 30px;">
                                            %s
                                        </td>
                                    </tr>
                                    <tr>
                                        <td style="background-color: #f9fafb; padding: 20px; text-align: center; border-top: 1px solid #e5e7eb;">
                                            <p style="color: #6b7280; font-size: 12px; margin: 0;">
                                                © 2025 Mecenas. Todos os direitos reservados.
                                            </p>
                                            <p style="color: #9ca3af; font-size: 11px; margin: 10px 0 0 0;">
                                                Você recebeu este email porque está cadastrado na plataforma Mecenas.
                                            </p>
                                        </td>
                                    </tr>
                                </table>
                            </td>
                        </tr>
                    </table>
                </body>
                </html>
                """.formatted(title, content);
    }

    private static final String BUTTON_STYLE =
            "background: linear-gradient(135deg, #0a5c33 0%, #17693d 100%); color: #ffffff; "
            + "padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: 600;";

    @Async
    public void sendWelcomeEmail(String to, String name) {
        String content = """
                <h2 style="color: #1f2937; margin: 0 0 20px 0;">Bem-vindo ao Mecenas, %s! 🎉</h2>
                <p style="color: #4b5563; line-height: 1.6;">
                    Estamos muito felizes em ter você conosco! O Mecenas é uma plataforma que conecta
                    criadores culturais com apoiadores e patrocinadores.
                </p>
                <p style="color: #4b5563; line-height: 1.6;">
                    Aqui você pode:
                </p>
                <ul style="color: #4b5563; line-height: 1.8;">
                    <li>Descobrir projetos culturais incríveis</li>
                    <li>Apoiar artistas e criadores</li>
                    <li>Conectar-se com parceiros</li>
                    <li>Acompanhar campanhas de financiamento</li>
                </ul>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="https://mecenas.app" style="%s">Explorar Projetos</a>
                </div>
                """.formatted(name, BUTTON_STYLE);
        send(to, "Bem-vindo ao Mecenas! 🎨", baseTemplate(content, "Bem-vindo ao Mecenas"));
    }

    @Async
    public void sendEmailVerification(String to, String name, String link) {
        String content = """
                <h2 style="color: #1f2937; margin: 0 0 20px 0;">Confirme seu e-mail</h2>
                <p style="color: #4b5563; line-height: 1.6;">
                    Olá, %s! Falta só um passo para ativar sua conta no Mecenas:
                    confirme que este e-mail é seu clicando no botão abaixo.
                </p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="%s" style="%s">Confirmar e-mail</a>
                </div>
                <p style="color: #9ca3af; font-size: 12px; line-height: 1.6;">
                    O link vale por 3 dias. Se você não criou esta conta, ignore este e-mail.
                </p>
                """.formatted(name, link, BUTTON_STYLE);
        send(to, "Confirme seu e-mail no Mecenas", baseTemplate(content, "Confirme seu e-mail"));
    }

    @Async
    public void sendPasswordReset(String to, String name, String link) {
        String content = """
                <h2 style="color: #1f2937; margin: 0 0 20px 0;">Redefinição de senha</h2>
                <p style="color: #4b5563; line-height: 1.6;">
                    Olá, %s! Recebemos um pedido para redefinir a senha da sua conta.
                    Clique no botão abaixo para escolher uma senha nova.
                </p>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="%s" style="%s">Redefinir senha</a>
                </div>
                <p style="color: #9ca3af; font-size: 12px; line-height: 1.6;">
                    O link vale por 1 hora e só pode ser usado uma vez. Se você não pediu
                    a redefinição, ignore este e-mail — sua senha continua a mesma.
                </p>
                """.formatted(name, link, BUTTON_STYLE);
        send(to, "Redefina sua senha no Mecenas", baseTemplate(content, "Redefinição de senha"));
    }

    @Async
    public void sendNewMessageNotification(String to, String senderName, String messagePreview,
                                           String workTitle) {
        String preview = messagePreview.length() > 200
                ? messagePreview.substring(0, 200) + "..."
                : messagePreview;
        String workInfo = workTitle == null ? ""
                : "<p style='color: #6b7280; font-size: 14px;'>Relacionado à obra: <strong>"
                        + workTitle + "</strong></p>";
        String content = """
                <h2 style="color: #1f2937; margin: 0 0 20px 0;">Nova mensagem! 💬</h2>
                <p style="color: #4b5563; line-height: 1.6;">
                    Você recebeu uma nova mensagem de <strong>%s</strong>:
                </p>
                <div style="background-color: #f3f4f6; padding: 15px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #7c3aed;">
                    <p style="color: #374151; margin: 0; font-style: italic;">"%s"</p>
                </div>
                %s
                <div style="text-align: center; margin: 30px 0;">
                    <a href="https://mecenas.app/chat" style="%s">Responder Mensagem</a>
                </div>
                """.formatted(senderName, preview, workInfo, BUTTON_STYLE);
        send(to, "Nova mensagem de " + senderName + " | Mecenas",
                baseTemplate(content, "Nova Mensagem"));
    }

    @Async
    public void sendDonationReceivedNotification(String to, String donorName, long amountBrl,
                                                 String workTitle, int campaignProgress) {
        String amount = formatBrl(amountBrl);
        String content = """
                <h2 style="color: #1f2937; margin: 0 0 20px 0;">Nova doação recebida! 🎉</h2>
                <p style="color: #4b5563; line-height: 1.6;">
                    Ótimas notícias! <strong>%s</strong> fez uma doação para sua obra.
                </p>
                <div style="background-color: #ecfdf5; padding: 20px; border-radius: 8px; margin: 20px 0; text-align: center;">
                    <p style="color: #059669; font-size: 32px; font-weight: bold; margin: 0;">%s</p>
                    <p style="color: #047857; margin: 10px 0 0 0;">para "%s"</p>
                </div>
                <div style="background-color: #f3f4f6; padding: 15px; border-radius: 8px; margin: 20px 0;">
                    <p style="color: #4b5563; margin: 0 0 10px 0;">Progresso da campanha:</p>
                    <div style="background-color: #e5e7eb; border-radius: 4px; height: 20px; overflow: hidden;">
                        <div style="background: linear-gradient(90deg, #7c3aed 0%%, #2563eb 100%%); height: 100%%; width: %d%%;"></div>
                    </div>
                    <p style="color: #6b7280; font-size: 14px; margin: 10px 0 0 0; text-align: right;">%d%% da meta</p>
                </div>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="https://mecenas.app/author/dashboard" style="%s">Ver Dashboard</a>
                </div>
                """.formatted(donorName, amount, workTitle,
                Math.min(campaignProgress, 100), campaignProgress, BUTTON_STYLE);
        send(to, "💰 Nova doação: " + amount + " para " + workTitle,
                baseTemplate(content, "Nova Doação"));
    }

    @Async
    public void sendCampaignMilestoneNotification(String to, String workTitle, int milestone,
                                                  long raisedBrl, long goalBrl) {
        String emoji = milestone < 100 ? "🎯" : "🏆";
        String message = milestone < 100
                ? "Sua campanha atingiu " + milestone + "% da meta!"
                : "Parabéns! Sua campanha atingiu 100% da meta!";
        String content = """
                <h2 style="color: #1f2937; margin: 0 0 20px 0;">%s %s</h2>
                <div style="text-align: center; margin: 30px 0;">
                    <p style="color: #7c3aed; font-size: 48px; font-weight: bold; margin: 0;">%d%%</p>
                    <p style="color: #4b5563; margin: 10px 0;">%s de %s</p>
                    <p style="color: #6b7280; font-size: 14px;">para "%s"</p>
                </div>
                <div style="background-color: #f3f4f6; padding: 15px; border-radius: 8px; margin: 20px 0;">
                    <div style="background-color: #e5e7eb; border-radius: 4px; height: 24px; overflow: hidden;">
                        <div style="background: linear-gradient(90deg, #7c3aed 0%%, #2563eb 100%%); height: 100%%; width: %d%%;"></div>
                    </div>
                </div>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="https://mecenas.app/author/dashboard" style="%s">Ver Campanha</a>
                </div>
                """.formatted(emoji, message, milestone, formatBrl(raisedBrl),
                formatBrl(goalBrl), workTitle, Math.min(milestone, 100), BUTTON_STYLE);
        send(to, emoji + " Campanha atingiu " + milestone + "%: " + workTitle,
                baseTemplate(content, "Marco da Campanha"));
    }

    @Async
    public void sendLiveReminder(String to, String liveTitle, String authorName,
                                 String scheduledAt, String liveLink) {
        String content = """
                <h2 style="color: #1f2937; margin: 0 0 20px 0;">🔴 Live começando em breve!</h2>
                <p style="color: #4b5563; line-height: 1.6;">
                    A live que você se inscreveu está quase começando!
                </p>
                <div style="background-color: #fef2f2; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #ef4444;">
                    <h3 style="color: #1f2937; margin: 0 0 10px 0;">%s</h3>
                    <p style="color: #4b5563; margin: 0;">Por: <strong>%s</strong></p>
                    <p style="color: #6b7280; margin: 10px 0 0 0;">📅 %s</p>
                </div>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="%s" style="background: linear-gradient(135deg, #ef4444 0%%, #dc2626 100%%); color: #ffffff; padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: 600;">
                        Assistir Live
                    </a>
                </div>
                """.formatted(liveTitle, authorName, scheduledAt, liveLink);
        send(to, "🔴 Live em breve: " + liveTitle, baseTemplate(content, "Lembrete de Live"));
    }

    @Async
    public void sendNewOfferNotification(String to, String partnerName, String workTitle,
                                         long offerValueBrl) {
        String value = formatBrl(offerValueBrl);
        String content = """
                <h2 style="color: #1f2937; margin: 0 0 20px 0;">Nova proposta de parceria! 🤝</h2>
                <p style="color: #4b5563; line-height: 1.6;">
                    Você recebeu uma nova proposta de parceria para sua obra!
                </p>
                <div style="background-color: #eff6ff; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #2563eb;">
                    <p style="color: #1e40af; margin: 0 0 10px 0;"><strong>%s</strong> quer apoiar:</p>
                    <p style="color: #1f2937; font-size: 18px; margin: 0;">"%s"</p>
                    <p style="color: #059669; font-size: 24px; font-weight: bold; margin: 15px 0 0 0;">%s</p>
                </div>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="https://mecenas.app/author/dashboard" style="%s">Ver Proposta</a>
                </div>
                """.formatted(partnerName, workTitle, value, BUTTON_STYLE);
        send(to, "🤝 Nova proposta: " + value + " para " + workTitle,
                baseTemplate(content, "Nova Proposta"));
    }

    @Async
    public void sendCampaignUpdateNotification(String to, String authorName, String updateTitle,
                                               String workTitle, String workId) {
        String content = """
                <h2 style="color: #1f2937; margin: 0 0 20px 0;">Nova atualização! 📣</h2>
                <p style="color: #4b5563; line-height: 1.6;">
                    <strong>%s</strong> publicou uma nova atualização na campanha
                    de <strong>"%s"</strong>:
                </p>
                <div style="background-color: #f3f4f6; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #7c3aed;">
                    <h3 style="color: #7c3aed; margin: 0 0 8px 0;">%s</h3>
                    <p style="color: #6b7280; font-size: 14px; margin: 0;">Acesse o projeto para ler a atualização completa.</p>
                </div>
                <div style="text-align: center; margin: 30px 0;">
                    <a href="https://mecenas.app/works/%s?tab=updates" style="%s">Ver Atualização</a>
                </div>
                <p style="color: #9ca3af; font-size: 13px; text-align: center; margin-top: 20px;">
                    Você recebeu este e-mail porque apoiou esta campanha no Mecenas.
                </p>
                """.formatted(authorName, workTitle, updateTitle, workId, BUTTON_STYLE);
        send(to, "📣 Nova atualização: " + updateTitle, baseTemplate(content, "Nova Atualização"));
    }

    public void send(String to, String subject, String html) {
        if (apiKey == null || apiKey.isBlank()) {
            log.info("RESEND_API_KEY nao configurada; e-mail '{}' para {} nao enviado (modo dev)",
                    subject, to);
            return;
        }
        try {
            http.post().uri("/emails")
                    .header("Authorization", "Bearer " + apiKey)
                    .body(Map.of("from", from, "to", to, "subject", subject, "html", html))
                    .retrieve()
                    .toBodilessEntity();
            log.info("E-mail enviado para {}", to);
        } catch (Exception e) {
            log.error("Erro ao enviar e-mail para {}: {}", to, e.getMessage());
        }
    }
}
