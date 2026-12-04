package com.mecenas.common;

import java.text.Normalizer;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/**
 * Busca textual simples e portátil (roda igual no Postgres e no H2 dos testes):
 * ignora acentos e maiúsculas, exige todos os termos (E lógico) e pontua pela
 * importância do campo onde cada termo apareceu (título vale mais que descrição).
 *
 * Suficiente para o catálogo atual (centenas de obras, já carregadas em memória
 * pelos serviços). Ao passar de ~10 mil obras, migrar para tsvector + índice GIN.
 */
public final class TextSearch {

    private TextSearch() {
    }

    /** Um campo pesquisável e o peso de um termo encontrado nele. */
    public record Field(String text, int weight) {
    }

    /** "Sertão Pixelado!" -> "sertao pixelado". */
    public static String normalize(String value) {
        if (value == null) {
            return "";
        }
        String semAcento = Normalizer.normalize(value, Normalizer.Form.NFD).replaceAll("\\p{M}", "");
        return semAcento.toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9]+", " ").trim();
    }

    /**
     * Termos da consulta, normalizados e sem repetição. Plural simples cai para o
     * singular ("livros" -> "livro") para casar com os dois textos.
     */
    public static List<String> tokens(String query) {
        Set<String> out = new LinkedHashSet<>();
        for (String t : normalize(query).split(" ")) {
            if (t.isEmpty()) {
                continue;
            }
            out.add(t.length() >= 4 && t.endsWith("s") ? t.substring(0, t.length() - 1) : t);
        }
        return new ArrayList<>(out);
    }

    /**
     * Pontuação da consulta contra os campos (já devem vir normalizados).
     * Zero se algum termo não aparece em nenhum campo; senão, soma o maior peso
     * de cada termo, com bônus quando o título começa pela consulta inteira.
     */
    public static int score(List<String> tokens, String normalizedQuery, Field title, Field... others) {
        if (tokens.isEmpty()) {
            return 0;
        }
        int total = 0;
        for (String token : tokens) {
            int best = title.text().contains(token) ? title.weight() : 0;
            for (Field f : others) {
                if (f.weight() > best && f.text().contains(token)) {
                    best = f.weight();
                }
            }
            if (best == 0) {
                return 0;
            }
            total += best;
        }
        if (!normalizedQuery.isEmpty() && title.text().startsWith(normalizedQuery)) {
            total += title.weight();
        }
        return total;
    }
}
