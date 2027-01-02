package com.quantx.order;

import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;

public interface OrderApprovalRepository extends JpaRepository<OrderApproval, Long> {

    Optional<OrderApproval> findByOrderId(String orderId);

    boolean existsByOrderId(String orderId);

    List<OrderApproval> findByStatusCode(String statusCode);
}
