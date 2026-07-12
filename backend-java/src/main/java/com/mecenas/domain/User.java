package com.mecenas.domain;

import com.fasterxml.jackson.annotation.JsonIgnore;
import jakarta.persistence.CollectionTable;
import jakarta.persistence.Column;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.Index;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.hibernate.annotations.ColumnDefault;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

@Entity
@Table(name = "users", indexes = {
        @Index(name = "ix_users_handle", columnList = "handle"),
        @Index(name = "ix_users_referral_code", columnList = "referral_code")
})
public class User extends BaseEntity {

    @Column(unique = true, nullable = false)
    public String email;

    @JsonIgnore
    public String passwordHash;

    /**
     * E-mail confirmado pelo link de verificação. Gate para criar obras e
     * campanhas. Default no banco p/ o ddl-auto conseguir adicionar a coluna
     * em tabela já populada.
     */
    @ColumnDefault("false")
    @Column(nullable = false)
    public boolean emailVerified = false;

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(name = "user_roles", joinColumns = @JoinColumn(name = "user_id"))
    @Column(name = "role")
    @Enumerated(EnumType.STRING)
    public List<Role> roles = new ArrayList<>(List.of(Role.READER));

    public Instant createdAt = Instant.now();

    // Perfil / KYC
    public String fullName;
    public String cpf;
    public String cnpj;
    public String companyName;
    public String birthDate;
    public String phone;

    @JdbcTypeCode(SqlTypes.JSON)
    public Map<String, String> address;

    public boolean termsAccepted = false;
    public Instant termsAcceptedAt;
    public boolean privacyAccepted = false;
    public Instant privacyAcceptedAt;
    public String kycStatus = "pending";
    public Instant kycVerifiedAt;
    public String kycRejectionReason;

    // Reputacao / gamificacao
    public String reputationLevel = "standard";
    public long totalDonatedBrl = 0;
    public int campaignsFunded = 0;
    public Instant reputationUpdatedAt;

    // LAZY: só é carregada quando lida (perfil/gamificação), não em todo request
    // autenticado. roles fica EAGER (necessária para authz) e é a única bag eager.
    @ElementCollection(fetch = FetchType.LAZY)
    @CollectionTable(name = "user_achievements", joinColumns = @JoinColumn(name = "user_id"))
    @Column(name = "achievement")
    public List<String> achievements = new ArrayList<>();

    public int points = 0;
    public int streakDays = 0;
    public Instant lastActivity;

    // Preferencias (estruturas livres -> JSONB)
    @JdbcTypeCode(SqlTypes.JSON)
    public Map<String, Object> partnerInterests = new HashMap<>();

    @JdbcTypeCode(SqlTypes.JSON)
    public Map<String, Object> sponsorPreferences = new HashMap<>();

    @JdbcTypeCode(SqlTypes.JSON)
    public Map<String, Boolean> emailPreferences = new HashMap<>();

    // Plano
    public String planType = "free";
    public Instant planExpiresAt;

    // Convites ("Convide um Amigo")
    public String referralCode;

    /** Conquistas de embaixador (campo separado de 'achievements' no Python). */
    @ElementCollection(fetch = FetchType.LAZY)
    @CollectionTable(name = "user_unlocked_achievements", joinColumns = @JoinColumn(name = "user_id"))
    @Column(name = "achievement")
    public List<String> unlockedAchievements = new ArrayList<>();

    /** Contadores denormalizados mantidos pelo modulo de follows. */
    public int followersCount = 0;
    public int followingCount = 0;

    // Moderacao (admin)
    public String accountStatus;      // active, suspended, banned
    public String moderationAction;
    public String moderationReason;
    public String moderatedBy;
    public Instant moderatedAt;
    public String kycReviewedBy;
    public Instant kycReviewedAt;

    // Perfil publico
    public String handle;

    @Column(length = 1000)
    public String bio;

    public String avatarUrl;
    public String coverUrl;

    @JdbcTypeCode(SqlTypes.JSON)
    public Map<String, String> socialLinks = new HashMap<>();

    /**
     * LGPD (direito ao esquecimento): apaga tudo que identifica a pessoa,
     * mantendo a linha para os registros financeiros retidos por lei.
     * Adicionou um campo pessoal novo nesta classe? Zere-o AQUI também.
     */
    public void anonymize() {
        email = "excluido-" + id + "@anonimo.mecenas.dev";
        name = "Usuário excluído";
        fullName = "Usuário excluído";
        passwordHash = null; // impossibilita login
        cpf = null;
        cnpj = null;
        companyName = null;
        birthDate = null;
        phone = null;
        address = null;
        bio = null;
        avatarUrl = null;
        coverUrl = null;
        handle = null;
        socialLinks = new HashMap<>();
        partnerInterests = new HashMap<>();
        sponsorPreferences = new HashMap<>();
        emailPreferences = new HashMap<>();
        referralCode = null;
        stripeCustomerId = null;
        roles = new ArrayList<>(List.of(Role.READER));
        emailVerified = false;
        accountStatus = "deleted";
    }

    // Integracao
    public String stripeCustomerId;

    /** Nome de exibicao curto (opcional; complementa full_name). */
    public String name;

    /** Nome de exibicao: name > full_name > parte local do e-mail. */
    @JsonIgnore
    public String displayName() {
        if (name != null && !name.isBlank()) {
            return name;
        }
        if (fullName != null && !fullName.isBlank()) {
            return fullName;
        }
        return email == null ? "" : email.split("@")[0];
    }

    public boolean hasRole(Role role) {
        return roles != null && roles.contains(role);
    }
}
