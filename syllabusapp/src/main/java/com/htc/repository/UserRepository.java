package com.htc.repository;

import com.htc.pojo.SyllabusesUser;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository truy vấn thông tin tài khoản người dùng phục vụ xác thực và phân quyền.
 */
@Repository
public interface UserRepository extends JpaRepository<SyllabusesUser, Long> {
    Optional<SyllabusesUser> findByUsername(String username);
}
