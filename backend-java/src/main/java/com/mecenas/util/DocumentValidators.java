package com.mecenas.util;

/** Validacao de CPF e CNPJ (porte fiel de helpers.validate_cpf / validate_cnpj). */
public final class DocumentValidators {

    private DocumentValidators() {
    }

    public static boolean validateCpf(String rawCpf) {
        if (rawCpf == null) {
            return false;
        }
        String cpf = rawCpf.replaceAll("\\D", "");
        if (cpf.length() != 11 || cpf.chars().distinct().count() == 1) {
            return false;
        }
        for (int i = 9; i < 11; i++) {
            int value = 0;
            for (int num = 0; num < i; num++) {
                value += Character.getNumericValue(cpf.charAt(num)) * ((i + 1) - num);
            }
            int digit = ((value * 10) % 11) % 10;
            if (digit != Character.getNumericValue(cpf.charAt(i))) {
                return false;
            }
        }
        return true;
    }

    public static boolean validateCnpj(String rawCnpj) {
        if (rawCnpj == null) {
            return false;
        }
        String cnpj = rawCnpj.replaceAll("\\D", "");
        if (cnpj.length() != 14 || cnpj.chars().distinct().count() == 1) {
            return false;
        }
        int[] weights1 = {5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2};
        int[] weights2 = {6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2};
        int sum1 = 0;
        for (int i = 0; i < 12; i++) {
            sum1 += Character.getNumericValue(cnpj.charAt(i)) * weights1[i];
        }
        int digit1 = 11 - (sum1 % 11);
        digit1 = digit1 >= 10 ? 0 : digit1;
        if (Character.getNumericValue(cnpj.charAt(12)) != digit1) {
            return false;
        }
        int sum2 = 0;
        for (int i = 0; i < 13; i++) {
            sum2 += Character.getNumericValue(cnpj.charAt(i)) * weights2[i];
        }
        int digit2 = 11 - (sum2 % 11);
        digit2 = digit2 >= 10 ? 0 : digit2;
        return Character.getNumericValue(cnpj.charAt(13)) == digit2;
    }
}
