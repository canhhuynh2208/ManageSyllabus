package com.htc.config;

import com.htc.pojo.SyllabusesUser;
import com.htc.repository.UserRepository;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.oauth2.core.DefaultOAuth2AuthenticatedPrincipal;
import org.springframework.security.oauth2.core.OAuth2AuthenticatedPrincipal;
import org.springframework.security.oauth2.core.OAuth2AuthenticationException;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class SecurityConfigTest {

    private final SecurityConfig securityConfig = new SecurityConfig();

    @Test
    void enrichAuthoritiesMapsSpecialistRole() {
        UserRepository userRepo = mock(UserRepository.class);
        SyllabusesUser user = new SyllabusesUser();
        user.setUsername("spec01");
        user.setUserRole("specialist");
        user.setIsActive(true);
        user.setIsSuperuser(false);
        when(userRepo.findByUsername("spec01")).thenReturn(Optional.of(user));

        OAuth2AuthenticatedPrincipal raw = new DefaultOAuth2AuthenticatedPrincipal(
                "spec01", Map.of("username", "spec01"), List.of());
        OAuth2AuthenticatedPrincipal enriched = securityConfig.enrichAuthorities(raw, userRepo);

        assertTrue(enriched.getAuthorities().stream()
                .map(GrantedAuthority::getAuthority)
                .anyMatch("specialist"::equals));
    }

    @Test
    void enrichAuthoritiesMapsSuperuserToAdmin() {
        UserRepository userRepo = mock(UserRepository.class);
        SyllabusesUser user = new SyllabusesUser();
        user.setUsername("super01");
        user.setUserRole("user");
        user.setIsActive(true);
        user.setIsSuperuser(true);
        when(userRepo.findByUsername("super01")).thenReturn(Optional.of(user));

        OAuth2AuthenticatedPrincipal raw = new DefaultOAuth2AuthenticatedPrincipal(
                "super01", Map.of("username", "super01"), List.of());
        OAuth2AuthenticatedPrincipal enriched = securityConfig.enrichAuthorities(raw, userRepo);

        assertTrue(enriched.getAuthorities().stream()
                .map(GrantedAuthority::getAuthority)
                .anyMatch("admin"::equals));
    }

    @Test
    void enrichAuthoritiesRejectsInactiveUser() {
        UserRepository userRepo = mock(UserRepository.class);
        SyllabusesUser user = new SyllabusesUser();
        user.setUsername("locked01");
        user.setUserRole("specialist");
        user.setIsActive(false);
        when(userRepo.findByUsername("locked01")).thenReturn(Optional.of(user));

        OAuth2AuthenticatedPrincipal raw = new DefaultOAuth2AuthenticatedPrincipal(
                "locked01", Map.of("username", "locked01"), List.of());
        assertThrows(OAuth2AuthenticationException.class,
                () -> securityConfig.enrichAuthorities(raw, userRepo));
    }
}
