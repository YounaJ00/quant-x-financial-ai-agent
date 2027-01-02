package com.quantx.order;

import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface OrderApprovalRepository extends JpaRepository<OrderApproval, Long> {

    Optional<OrderApproval> findByOrderId(String orderId);

    boolean existsByOrderId(String orderId);

    List<OrderApproval> findByStatusCode(String statusCode);

    @Modifying
    @Query("""
            update OrderApproval approval
            set approval.statusCode = :coreStatusCode
            where approval.orderId = :orderId and approval.statusCode = 'PENDING'
            """)
    int updatePendingStatus(@Param("orderId") String orderId, @Param("coreStatusCode") String coreStatusCode);
}
