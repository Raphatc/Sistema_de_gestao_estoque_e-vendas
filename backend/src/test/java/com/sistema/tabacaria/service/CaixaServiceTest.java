package com.sistema.tabacaria.service;

import com.sistema.tabacaria.model.Caixa;
import com.sistema.tabacaria.model.Venda;
import com.sistema.tabacaria.repository.CaixaRepository;
import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.web.server.ResponseStatusException;
import java.util.List;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.mockito.ArgumentMatchers.any;

class CaixaServiceTest {
    @Test
    void paymentAndReversalRestoreOnlyTheDebtActuallyReduced() {
        for (double debt : new double[]{0, 10, 100}) {
            var caixa = new Caixa();
            caixa.setSaldo(0.0);
            caixa.setDivida(debt);
            var repository = mock(CaixaRepository.class);
            when(repository.findAllForUpdate()).thenReturn(List.of(caixa));
            when(repository.save(any(Caixa.class))).thenAnswer(i -> i.getArgument(0));
            var service = new CaixaService();
            ReflectionTestUtils.setField(service, "repository", repository);
            var sale = new Venda();
            sale.setFaturamento(25.0);

            service.registrarPagamento(sale);
            assertEquals(Math.min(debt, 25), sale.getDividaAbatida());
            assertEquals(25.0, caixa.getSaldo());
            assertEquals(Math.max(0, debt - 25), caixa.getDivida());
            service.reverterPagamento(sale);
            assertEquals(0.0, caixa.getSaldo());
            assertEquals(debt, caixa.getDivida());
        }
    }

    @Test
    void legacyPaymentWithoutDebtHistoryIsRejectedWithoutChangingCash() {
        var repository = mock(CaixaRepository.class);
        var service = new CaixaService();
        ReflectionTestUtils.setField(service, "repository", repository);
        var sale = new Venda();
        sale.setFaturamento(25.0);
        var error = assertThrows(ResponseStatusException.class, () -> service.reverterPagamento(sale));
        assertEquals(409, error.getStatusCode().value());
        verifyNoInteractions(repository);
    }

    @Test
    void impossibleDebtEffectIsRejected() {
        var service = new CaixaService();
        var sale = new Venda();
        sale.setFaturamento(25.0);
        sale.setDividaAbatida(26.0);
        assertThrows(ResponseStatusException.class, () -> service.reverterPagamento(sale));
    }
}
