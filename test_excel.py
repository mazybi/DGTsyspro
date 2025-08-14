#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
from io import BytesIO
from datetime import datetime

def create_test_excel():
    """إنشاء ملف Excel تجريبي"""
    try:
        # بيانات تجريبية
        data = {
            'الفئة': ['القيادة والاستراتيجية', 'الشفافية والإفصاح', 'المساءلة والرقابة'],
            'المعيار': ['LDR.1.1', 'TRN.1.1', 'ACC.1.1'],
            'الوصف': ['وصف المعيار الأول', 'وصف المعيار الثاني', 'وصف المعيار الثالث'],
            'الأولوية': ['P1', 'P2', 'P3'],
            'الدرجة (1-5)': ['', '', ''],
            'التعليقات': ['', '', '']
        }
        
        # إنشاء DataFrame
        df = pd.DataFrame(data)
        
        # حفظ كملف Excel
        filename = f'test_excel_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        df.to_excel(filename, sheet_name='معايير التقييم', index=False, engine='openpyxl')
        
        print(f"تم إنشاء الملف بنجاح: {filename}")
        return True
        
    except Exception as e:
        print(f"خطأ في إنشاء الملف: {e}")
        return False

if __name__ == "__main__":
    create_test_excel() 