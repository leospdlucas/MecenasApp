package com.mecenas.domain;

/** Pergunta e resposta do FAQ de uma campanha (embutido em Campaign.faq). */
public class FaqItem {
    public String question;
    public String answer;

    public FaqItem() {
    }

    public FaqItem(String question, String answer) {
        this.question = question;
        this.answer = answer;
    }
}
