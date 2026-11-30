package com.sistema.tabacaria.repository;

import com.sistema.tabacaria.model.Caixa;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import jakarta.persistence.LockModeType;
import java.util.List;

@Repository
public interface CaixaRepository extends JpaRepository<Caixa, Long> {
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select c from Caixa c order by c.id")
    List<Caixa> findAllForUpdate();
}
