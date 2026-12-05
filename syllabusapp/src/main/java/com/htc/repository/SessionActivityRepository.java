package com.htc.repository;

import com.htc.pojo.SyllabusesTeachingsession;
import com.htc.pojo.SyllabusesTeachingsessionactivity;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository thao tác bảng syllabuses_teachingsessionactivity.
 */
@Repository
public interface SessionActivityRepository extends JpaRepository<SyllabusesTeachingsessionactivity, Long> {
    List<SyllabusesTeachingsessionactivity> findByTeachingSessionId(SyllabusesTeachingsession s);
}
