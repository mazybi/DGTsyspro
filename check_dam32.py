#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سكريبت فحص التفاصيل الكاملة لـ DAM.3.2 في ملف Excel
"""

import pandas as pd

def check_dam32_details():
    """فحص التفاصيل الكاملة لـ DAM.3.2"""
    
    try:
        # قراءة ورقة عمل DAM
        print("📖 جاري قراءة ورقة عمل DAM...")
        df = pd.read_excel('specifications_organized_clean.xlsx', sheet_name='DAM')
        
        print(f"✅ تم قراءة ورقة عمل DAM بنجاح")
        print(f"📊 عدد الصفوف: {len(df)}")
        print(f"📋 الأعمدة: {list(df.columns)}")
        
        # البحث عن DAM.3.2
        print("\n🔍 البحث عن DAM.3.2...")
        
        for idx, row in df.iterrows():
            if 'id' in df.columns and pd.notna(row['id']):
                criterion_id = str(row['id']).strip()
                if 'DAM.3.2' in criterion_id:
                    print(f"\n🎯 تم العثور على DAM.3.2 في الصف {idx + 1}")
                    print(f"📋 معرف المعيار: {criterion_id}")
                    
                    # عرض جميع البيانات في هذا الصف
                    print(f"\n📄 جميع البيانات في الصف:")
                    for col in df.columns:
                        if pd.notna(row[col]):
                            print(f"  - {col}: {row[col]}")
                    
                    # عرض التفاصيل الكاملة
                    if 'specification' in df.columns and pd.notna(row['specification']):
                        print(f"\n📝 التفاصيل الكاملة:")
                        print(f"{row['specification']}")
                    
                    break
        
        # البحث عن جميع المعايير التي تحتوي على DAM.3.2
        print(f"\n🔍 البحث عن جميع الصفوف التي تحتوي على DAM.3.2...")
        dam32_rows = []
        
        for idx, row in df.iterrows():
            for col in df.columns:
                if pd.notna(row[col]):
                    text = str(row[col])
                    if 'DAM.3.2' in text:
                        dam32_rows.append((idx, col, text))
        
        if dam32_rows:
            print(f"✅ تم العثور على {len(dam32_rows)} صف يحتوي على DAM.3.2:")
            for idx, col, text in dam32_rows:
                print(f"\n📋 الصف {idx + 1}, العمود: {col}")
                print(f"النص: {text[:200]}...")
        else:
            print("❌ لم يتم العثور على DAM.3.2")
        
        # عرض جميع الصفوف للفحص
        print(f"\n📋 جميع الصفوف في ورقة DAM:")
        for idx, row in df.iterrows():
            if 'id' in df.columns and pd.notna(row['id']):
                criterion_id = str(row['id']).strip()
                print(f"  الصف {idx + 1}: {criterion_id}")
                
                if 'specification' in df.columns and pd.notna(row['specification']):
                    spec = str(row['specification'])
                    print(f"    التفاصيل: {spec[:100]}...")
        
    except Exception as e:
        print(f"❌ خطأ في فحص DAM.3.2: {e}")

if __name__ == "__main__":
    check_dam32_details() 