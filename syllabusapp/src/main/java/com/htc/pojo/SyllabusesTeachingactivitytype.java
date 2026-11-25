package com.htc.pojo;

import jakarta.persistence.Basic;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.persistence.Temporal;
import jakarta.persistence.TemporalType;
import java.io.Serializable;
import java.util.Date;

/**
 * Entity ánh xạ bảng syllabuses_teachingactivitytype.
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

    @Basic(optional = false)
    @Column(name = "created_date")
    @Temporal(TemporalType.TIMESTAMP)
    private Date createdDate;

    /**
     * Khởi tạo mặc định SyllabusesTeachingactivitytype.
     */
    public SyllabusesTeachingactivitytype() {
    }

    /**
     * Khởi tạo SyllabusesTeachingactivitytype theo ID.
     *
     * @param id định danh loại hoạt động
     */
    public SyllabusesTeachingactivitytype(Long id) {
        this.id = id;
    }

    /**
     * Lấy ID loại hoạt động học tập.
     *
     * @return ID loại hoạt động
     */
    public Long getId() {
        return id;
    }

    /**
     * Gán ID loại hoạt động học tập.
     *
     * @param id ID loại hoạt động
     */
    public void setId(Long id) {
        this.id = id;
    }

    /**
     * Lấy tên loại hoạt động học tập.
     *
     * @return tên loại hoạt động
     */
    public String getName() {
        return name;
    }

    /**
     * Gán tên loại hoạt động học tập.
     *
     * @param name tên loại hoạt động
     */
    public void setName(String name) {
        this.name = name;
    }

    /**
     * Lấy thời điểm tạo bản ghi.
     *
     * @return ngày giờ tạo
     */
    public Date getCreatedDate() {
        return createdDate;
    }

    /**
     * Gán thời điểm tạo bản ghi.
     *
     * @param createdDate ngày giờ tạo
     */
    public void setCreatedDate(Date createdDate) {
        this.createdDate = createdDate;
    }

    /** {@inheritDoc} */
    @Override
    public int hashCode() {
        return id != null ? id.hashCode() : 0;
    }

    /** {@inheritDoc} */
    @Override
    public boolean equals(Object object) {
        if (!(object instanceof SyllabusesTeachingactivitytype)) {
            return false;
        }
        SyllabusesTeachingactivitytype other = (SyllabusesTeachingactivitytype) object;
        return (this.id != null || other.id == null) && (this.id == null || this.id.equals(other.id));
    }

    /** {@inheritDoc} */
    @Override
    public String toString() {
        return "com.htc.pojo.SyllabusesTeachingactivitytype[ id=" + id + " ]";
    }
}
