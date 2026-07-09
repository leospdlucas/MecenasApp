package com.mecenas.repository;

import com.mecenas.domain.ChatMessage;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface ChatMessageRepository extends JpaRepository<ChatMessage, String> {

    /** Ultimas 100 mensagens enviadas ou recebidas (para montar a lista de conversas). */
    List<ChatMessage> findTop100ByFromUserIdOrToUserIdOrderByCreatedAtDesc(String fromUserId,
                                                                           String toUserId);

    @Query("""
            select m from ChatMessage m
            where (m.fromUserId = :a and m.toUserId = :b)
               or (m.fromUserId = :b and m.toUserId = :a)
            order by m.createdAt asc
            """)
    List<ChatMessage> findConversation(@Param("a") String userA, @Param("b") String userB);

    @Modifying
    @Query("""
            update ChatMessage m set m.read = true
            where m.fromUserId = :from and m.toUserId = :to and m.read = false
            """)
    int markConversationRead(@Param("from") String fromUserId, @Param("to") String toUserId);
}
