package com.sistema.tabacaria.config;

import org.junit.jupiter.api.Test;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import static org.junit.jupiter.api.Assertions.*;

class SecurityConfigTest {
    @Test
    void allowsOneExplicitAdminWithBcrypt() {
        var config = new SecurityConfig();
        var encoder = config.passwordEncoder();
        var users = config.userDetailsService(encoder, "admin", "TestOnly-StrongPassword", "", "", "", "");
        var admin = users.loadUserByUsername("admin");
        assertTrue(encoder.matches("TestOnly-StrongPassword", admin.getPassword()));
        assertTrue(admin.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN")));
        assertThrows(UsernameNotFoundException.class, () -> users.loadUserByUsername(""));
    }

    @Test
    void rejectsIncompleteOptionalAccountAndEmptyPrimaryPassword() {
        var config = new SecurityConfig();
        var encoder = config.passwordEncoder();
        assertThrows(IllegalStateException.class,
            () -> config.userDetailsService(encoder, "admin", "TestOnly-StrongPassword", "operator", "", "", ""));
        assertThrows(IllegalStateException.class,
            () -> config.userDetailsService(encoder, "admin", "", "", "", "", ""));
    }

    @Test
    void retainsThreeAccountConfiguration() {
        var config = new SecurityConfig();
        var users = config.userDetailsService(config.passwordEncoder(),
            "first", "TestOnly-One", "second", "TestOnly-Two", "third", "TestOnly-Three");
        assertNotNull(users.loadUserByUsername("second"));
        assertNotNull(users.loadUserByUsername("third"));
    }
}
