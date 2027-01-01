package com.quantx.order;

import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;

public interface OrderApprovalRepository extends JpaRepository<OrderApproval, Long> {

    Optional<OrderApproval> findByOrderId(String orderId);
}
