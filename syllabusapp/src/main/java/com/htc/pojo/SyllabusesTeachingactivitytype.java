package com.htc.pojo;

import jakarta.persistence.Basic;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.io.Serializable;

/**
 * Entity ánh xạ bảng syllabuses_teachingactivitytype.
 * Chỉ lưu id và name, các trường dư thừa (code, color, position, is_active) đã xóa.
 */
@Entity
@Table(name = "syllabuses_teachingactivitytype")
public class SyllabusesTeachingactivitytype implements Serializable {

    private static final long serialVersionUID = 1L;

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Basic(optional = false)
    @Column(name = "id")
    private Long id;

    @Basic(optional = false)
    @Column(name = "name")
    private String name;

    public SyllabusesTeachingactivitytype() {
    }

    public SyllabusesTeachingactivitytype(Long id) {
        this.id = id;
    }

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    @Override
    public int hashCode() {
        return id != null ? id.hashCode() : 0;
    }

    @Override
    public boolean equals(Object object) {
        if (!(object instanceof SyllabusesTeachingactivitytype)) {
            return false;
        }
        SyllabusesTeachingactivitytype other = (SyllabusesTeachingactivitytype) object;
        return (this.id != null || other.id == null) && (this.id == null || this.id.equals(other.id));
    }

    @Override
    public String toString() {
        return "com.htc.pojo.SyllabusesTeachingactivitytype[ id=" + id + " ]";
    }
}
