package com.htc.pojo;

import jakarta.persistence.Basic;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.Lob;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import jakarta.persistence.Temporal;
import jakarta.persistence.TemporalType;
import java.io.Serializable;
import java.util.Date;

/**
 * Entity ánh xạ bảng syllabuses_teachingsessionactivity.
 */
@Entity
@Table(name = "syllabuses_teachingsessionactivity")
public class SyllabusesTeachingsessionactivity implements Serializable {

    private static final long serialVersionUID = 1L;

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Basic(optional = false)
    @Column(name = "id")
    private Long id;

    @JoinColumn(name = "teaching_session_id", referencedColumnName = "id")
    @ManyToOne(optional = false)
    private SyllabusesTeachingsession teachingSessionId;

    @Basic(optional = false)
    @Column(name = "name", length = 150)
    private String name;

    @Lob
    @Column(name = "content")
    private String content;

    @Basic(optional = false)
    @Column(name = "hours")
    private double hours;

    @Basic(optional = false)
    @Column(name = "position")
    private int position;

    @Basic(optional = false)
    @Column(name = "created_date")
    @Temporal(TemporalType.TIMESTAMP)
    private Date createdDate;

    /**
     * Khởi tạo mặc định SyllabusesTeachingsessionactivity.
     */
    public SyllabusesTeachingsessionactivity() {
    }

    /**
     * Khởi tạo SyllabusesTeachingsessionactivity theo ID.
     *
     * @param id định danh bản ghi hoạt động
     */
    public SyllabusesTeachingsessionactivity(Long id) {
        this.id = id;
    }

    /**
     * Lấy ID bản ghi hoạt động buổi học.
     *
     * @return ID hoạt động
     */
    public Long getId() {
        return id;
    }

    /**
     * Gán ID bản ghi hoạt động buổi học.
     *
     * @param id ID hoạt động
     */
    public void setId(Long id) {
        this.id = id;
    }

    /**
     * Lấy buổi học liên kết.
     *
     * @return đối tượng buổi học
     */
    public SyllabusesTeachingsession getTeachingSessionId() {
        return teachingSessionId;
    }

    /**
     * Gán buổi học liên kết.
     *
     * @param teachingSessionId đối tượng buổi học
     */
    public void setTeachingSessionId(SyllabusesTeachingsession teachingSessionId) {
        this.teachingSessionId = teachingSessionId;
    }

    /**
     * Lấy tên hoạt động học tập.
     *
     * @return tên hoạt động
     */
    public String getName() {
        return name;
    }

    /**
     * Gán tên hoạt động học tập.
     *
     * @param name tên hoạt động
     */
    public void setName(String name) {
        this.name = name;
    }

    /**
     * Lấy thứ tự hiển thị hoạt động.
     *
     * @return vị trí hoạt động
     */
    public int getPosition() {
        return position;
    }

    /**
     * Gán thứ tự hiển thị hoạt động.
     *
     * @param position vị trí hoạt động
     */
    public void setPosition(int position) {
        this.position = position;
    }

    /**
     * Lấy nội dung chi tiết hoạt động.
     *
     * @return chuỗi nội dung hoạt động
     */
    public String getContent() {
        return content;
    }

    /**
     * Gán nội dung chi tiết hoạt động.
     *
     * @param content chuỗi nội dung hoạt động
     */
    public void setContent(String content) {
        this.content = content;
    }

    /**
     * Lấy số giờ của hoạt động.
     *
     * @return số giờ
     */
    public double getHours() {
        return hours;
    }

    /**
     * Gán số giờ của hoạt động.
     *
     * @param hours số giờ
     */
    public void setHours(double hours) {
        this.hours = hours;
    }

    /**
     * Lấy ngày giờ tạo bản ghi.
     *
     * @return ngày giờ tạo
     */
    public Date getCreatedDate() {
        return createdDate;
    }

    /**
     * Gán ngày giờ tạo bản ghi.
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
        if (!(object instanceof SyllabusesTeachingsessionactivity)) {
            return false;
        }
        SyllabusesTeachingsessionactivity other = (SyllabusesTeachingsessionactivity) object;
        return (this.id != null || other.id == null) && (this.id == null || this.id.equals(other.id));
    }

    /** {@inheritDoc} */
    @Override
    public String toString() {
        return "com.htc.pojo.SyllabusesTeachingsessionactivity[ id=" + id + " ]";
    }
}
