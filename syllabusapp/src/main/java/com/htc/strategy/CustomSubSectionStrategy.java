/*
 * Click nbfs://nbhost/SystemFileSystem/Templates/Licenses/license-default.txt to change this license
 * Click nbfs://nbhost/SystemFileSystem/Templates/Classes/Class.java to edit this template
 */
package com.htc.strategy;

import com.htc.pojo.SyllabusesSubsection;

/**
 *
 * @author Admin
 */
public interface CustomSubSectionStrategy {
    String getType(); // "text", "selection", "table"
    void cloneData(Long oldSubId, SyllabusesSubsection savedNewSub);

    /**
     * Clone dữ liệu từ tiểu mục cũ sang tiểu mục mới kèm tham chiếu cấu hình từ template mới.
     *
     * @param oldSubId ID tiểu mục cũ
     * @param newTplSubId ID tiểu mục trên template mới
     * @param savedNewSub tiểu mục đích đã lưu
     */
    default void cloneData(Long oldSubId, Long newTplSubId, SyllabusesSubsection savedNewSub) {
        cloneData(oldSubId, savedNewSub);
    }

    void initNewData(Long subId, SyllabusesSubsection newSub);
}
