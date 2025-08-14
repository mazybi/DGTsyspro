from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import plotly.graph_objs as go
import plotly.utils
import json
import os
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from io import BytesIO
import os
import arabic_reshaper
from bidi.algorithm import get_display
from weasyprint import HTML, CSS
from zipfile import ZipFile
import pandas as pd
from standards_config import load_unique_standards, get_stats, get_criteria_by_domain, ORIGINAL_COUNT

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///governance_system.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# نماذج قاعدة البيانات
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='user')
    organization = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

class Assessment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    organization_name = db.Column(db.String(100), nullable=False)
    assessment_date = db.Column(db.DateTime, default=datetime.utcnow)
    total_score = db.Column(db.Float, default=0)
    simple_percentage = db.Column(db.Float, default=0)
    assessment_type = db.Column(db.String(50), default='comprehensive')  # نوع التقييم
    compliance_level = db.Column(db.String(20))
    status = db.Column(db.String(20), default='pending')

class AssessmentDetail(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    assessment_id = db.Column(db.Integer, db.ForeignKey('assessment.id'), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    criterion = db.Column(db.String(200), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    max_score = db.Column(db.Integer, default=5)
    comments = db.Column(db.Text)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def process_arabic_text(text):
    """معالجة النص العربي للعرض في PDF"""
    try:
        if isinstance(text, str):
            # استخدام arabic-reshaper لمعالجة النص العربي
            reshaped_text = arabic_reshaper.reshape(text)
            # معالجة اتجاه النص
            bidi_text = get_display(reshaped_text)
            return bidi_text
        return text
    except Exception as e:
        # في حالة الفشل، استخدم النص الأصلي مع معالجة بسيطة
        try:
            if isinstance(text, str):
                # تحويل النص إلى Unicode صحيح
                return text.encode('utf-8', errors='ignore').decode('utf-8')
        except:
            pass
        print(f"Error processing Arabic text: {e}")
        return text

def create_html_report(assessment, details, strengths, weaknesses, critical_issues):
    """إنشاء تقرير HTML مع دعم كامل للغة العربية"""
    
    # تحليل البيانات
    total_criteria = len(details)
    strengths_count = len(strengths)
    weaknesses_count = len(weaknesses)
    critical_count = len(critical_issues) if critical_issues else 0
    
    html_content = f"""
    <!DOCTYPE html>
    <html dir="rtl" lang="ar">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>تقرير تقييم الحوكمة والتقييم الشامل</title>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@300;400;600;700&display=swap');
            
            body {{
                font-family: 'Cairo', Arial, sans-serif;
                margin: 0;
                padding: 20px;
                background-color: #f8f9fa;
                direction: rtl;
            }}
            
            .container {{
                max-width: 1200px;
                margin: 0 auto;
                background: white;
                padding: 30px;
                border-radius: 10px;
                box-shadow: 0 0 20px rgba(0,0,0,0.1);
            }}
            
            .header {{
                text-align: center;
                margin-bottom: 30px;
                border-bottom: 3px solid #007bff;
                padding-bottom: 20px;
            }}
            
            .header h1 {{
                color: #007bff;
                font-size: 28px;
                margin: 0;
                font-weight: 700;
            }}
            
            .header h2 {{
                color: #6c757d;
                font-size: 18px;
                margin: 10px 0 0 0;
                font-weight: 400;
            }}
            
            .info-section {{
                background: #f8f9fa;
                padding: 20px;
                border-radius: 8px;
                margin-bottom: 30px;
            }}
            
            .info-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 15px;
                margin-bottom: 20px;
            }}
            
            .info-item {{
                background: white;
                padding: 15px;
                border-radius: 6px;
                border-left: 4px solid #007bff;
            }}
            
            .info-item h3 {{
                margin: 0 0 10px 0;
                color: #007bff;
                font-size: 16px;
            }}
            
            .info-item p {{
                margin: 0;
                font-size: 18px;
                font-weight: 600;
                color: #333;
            }}
            
            .section {{
                margin-bottom: 30px;
            }}
            
            .section h3 {{
                color: #007bff;
                font-size: 20px;
                margin-bottom: 15px;
                border-bottom: 2px solid #e9ecef;
                padding-bottom: 10px;
            }}
            
            .critical-alert {{
                background: #f8d7da;
                border: 1px solid #f5c6cb;
                color: #721c24;
                padding: 15px;
                border-radius: 6px;
                margin-bottom: 20px;
            }}
            
            .strengths-section {{
                background: #d4edda;
                border: 1px solid #c3e6cb;
                padding: 15px;
                border-radius: 6px;
                margin-bottom: 20px;
            }}
            
            .weaknesses-section {{
                background: #fff3cd;
                border: 1px solid #ffeaa7;
                padding: 15px;
                border-radius: 6px;
                margin-bottom: 20px;
            }}
            
            .table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 15px;
            }}
            
            .table th, .table td {{
                border: 1px solid #dee2e6;
                padding: 12px;
                text-align: right;
            }}
            
            .table th {{
                background-color: #007bff;
                color: white;
                font-weight: 600;
            }}
            
            .table tr:nth-child(even) {{
                background-color: #f8f9fa;
            }}
            
            .score-badge {{
                background: #007bff;
                color: white;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 12px;
                font-weight: 600;
            }}
            
            .priority-badge {{
                background: #28a745;
                color: white;
                padding: 2px 6px;
                border-radius: 3px;
                font-size: 10px;
            }}
            
            .priority-p1 {{
                background: #dc3545;
            }}
            
            .priority-p2 {{
                background: #ffc107;
                color: #212529;
            }}
            
            .priority-p3 {{
                background: #6c757d;
            }}
            
            .recommendations {{
                background: #e7f3ff;
                border: 1px solid #b3d9ff;
                padding: 20px;
                border-radius: 6px;
                margin-top: 20px;
            }}
            
            .recommendations h4 {{
                color: #007bff;
                margin-top: 0;
            }}
            
            .recommendations ul {{
                margin: 10px 0;
                padding-right: 20px;
            }}
            
            .recommendations li {{
                margin-bottom: 8px;
            }}
            
            @media print {{
                body {{
                    background: white;
                }}
                .container {{
                    box-shadow: none;
                    padding: 0;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>تقرير تقييم الحوكمة والتقييم الشامل</h1>
                <h2>نظام إدارة البيانات الوطني (NDMO)</h2>
            </div>
            
            <div class="info-section">
                <h3>معلومات التقييم</h3>
                <div class="info-grid">
                    <div class="info-item">
                        <h3>اسم المنظمة</h3>
                        <p>{assessment.organization_name}</p>
                    </div>
                    <div class="info-item">
                        <h3>تاريخ التقييم</h3>
                        <p>{assessment.assessment_date.strftime('%Y-%m-%d')}</p>
                    </div>
                    <div class="info-item">
                        <h3>إجمالي النقاط</h3>
                        <p>{assessment.total_score:.2f}</p>
                    </div>
                    <div class="info-item">
                        <h3>نسبة الامتثال</h3>
                        <p>{assessment.simple_percentage:.1f}%</p>
                    </div>
                    <div class="info-item">
                        <h3>مستوى الامتثال</h3>
                        <p>{assessment.compliance_level}</p>
                    </div>
                </div>
                
                <div class="info-grid">
                    <div class="info-item">
                        <h3>عدد المعايير المقيّمة</h3>
                        <p>{total_criteria}</p>
                    </div>
                    <div class="info-item">
                        <h3>نقاط القوة</h3>
                        <p>{strengths_count}</p>
                    </div>
                    <div class="info-item">
                        <h3>مجالات التحسين</h3>
                        <p>{weaknesses_count}</p>
                    </div>
                    <div class="info-item">
                        <h3>القضايا الحرجة</h3>
                        <p>{critical_count}</p>
                    </div>
                </div>
            </div>
    """
    
    # إضافة القضايا الحرجة
    if critical_issues:
        html_content += """
            <div class="section">
                <div class="critical-alert">
                    <h3>⚠️ القضايا الحرجة (P1) - تتطلب معالجة فورية</h3>
                    <ul>
        """
        for issue in critical_issues:
            html_content += f"""
                        <li><strong>{issue['criterion']}</strong> ({issue['score']}/5) - {issue['priority']}</li>
            """
        html_content += """
                    </ul>
                </div>
            </div>
        """
    
    # إضافة نقاط القوة
    if strengths:
        html_content += """
            <div class="section">
                <div class="strengths-section">
                    <h3>✅ نقاط القوة</h3>
                    <ul>
        """
        for strength in strengths[:10]:  # أول 10 نقاط قوة
            priority_class = f"priority-{strength['priority'].lower()}"
            html_content += f"""
                        <li><strong>{strength['criterion']}</strong> ({strength['score']}/5) - <span class="priority-badge {priority_class}">{strength['priority']}</span></li>
            """
        html_content += """
                    </ul>
                </div>
            </div>
        """
    
    # إضافة مجالات التحسين
    if weaknesses:
        html_content += """
            <div class="section">
                <div class="weaknesses-section">
                    <h3>⚠️ مجالات التحسين</h3>
                    <ul>
        """
        for weakness in weaknesses[:10]:  # أول 10 مجالات تحسين
            priority_class = f"priority-{weakness['priority'].lower()}"
            html_content += f"""
                        <li><strong>{weakness['criterion']}</strong> ({weakness['score']}/5) - <span class="priority-badge {priority_class}">{weakness['priority']}</span></li>
            """
        html_content += """
                    </ul>
                </div>
            </div>
        """
    
    # إضافة التوصيات
    html_content += """
            <div class="section">
                <div class="recommendations">
                    <h3>📋 التوصيات والخطوات التالية</h3>
    """
    
    if critical_issues:
        html_content += """
                    <h4>أولوية عالية (P1):</h4>
                    <ul>
                        <li>معالجة القضايا الحرجة فوراً</li>
                        <li>تطوير استراتيجية شاملة لإدارة البيانات</li>
                        <li>تعيين المسؤولين المطلوبين</li>
                        <li>تطوير السياسات والإجراءات</li>
                    </ul>
        """
    
    html_content += """
                    <h4>أولوية متوسطة (P2):</h4>
                    <ul>
                        <li>تحسين جودة البيانات</li>
                        <li>تطوير كتالوج البيانات</li>
                        <li>تحسين عمليات البيانات</li>
                        <li>تعزيز حماية البيانات الشخصية</li>
                    </ul>
                </div>
            </div>
            
            <div class="section">
                <h3>📊 تفاصيل التقييم الكاملة</h3>
                <table class="table">
                    <thead>
                        <tr>
                            <th>الفئة</th>
                            <th>المعيار</th>
                            <th>النقاط</th>
                            <th>الحد الأقصى</th>
                            <th>النسبة %</th>
                            <th>التعليقات</th>
                        </tr>
                    </thead>
                    <tbody>
    """
    
    # إضافة تفاصيل التقييم
    for detail in details:
        percentage = (detail.score / detail.max_score) * 100
        priority_class = f"priority-{detail.priority.lower()}" if hasattr(detail, 'priority') else ""
        html_content += f"""
                        <tr>
                            <td><strong>{detail.category}</strong></td>
                            <td>{detail.criterion}</td>
                            <td><span class="score-badge">{detail.score}</span></td>
                            <td>{detail.max_score}</td>
                            <td>{percentage:.1f}%</td>
                            <td>{detail.comments or '-'}</td>
                        </tr>
        """
    
    html_content += """
                    </tbody>
                </table>
            </div>
            
            <div class="section">
                <h3>📝 خاتمة</h3>
                <p>هذا التقرير يقدم تقييماً شاملاً لوضع المنظمة في مجال إدارة البيانات والامتثال لمعايير NDMO. يوصى باتباع التوصيات المذكورة أعلاه لتحسين مستوى الامتثال وتحقيق أفضل الممارسات في إدارة البيانات.</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html_content

# المعايير الشاملة لـ NDMO - نظام التقييم الاحترافي
# تم استخراجها من ملف ndmo_interactive_enhanced.xlsx بالتفاصيل الكاملة
from clean_criteria import GOVERNANCE_CRITERIA

def get_filtered_criteria(assessment_type):
    """تصفية المعايير حسب نوع التقييم"""
    # قراءة المعايير الفريدة من ملف JSON
    criteria_by_domain = get_criteria_by_domain()
    
    # تحويل رمز المجال إلى اسم كامل
    domain_names = {
        'BIA': 'Business Intelligence and Analytics',
        'DAM': 'Data Architecture and Modelling',
        'DC': 'Data Classification',
        'DCM': 'Data Catalog and Metadata',
        'DG': 'Data Governance',
        'DO': 'Data Operations',
        'DQ': 'Data Quality',
        'DSI': 'Data Sharing and Interoperability',
        'DVR': 'Data Value Realization',
        'FOI': 'Freedom of Information',
        'MCM': 'Metadata and Content Management',
        'OD': 'Open Data',
        'PDP': 'Personal Data Protection',
        'RMD': 'Reference and Master Data',
        'SP': 'Special Projects',
        'DCL': 'Data Classification (Legacy)'
    }
    
    # تحويل البيانات إلى التنسيق المطلوب
    all_criteria = {}
    for domain_code, domain_criteria in criteria_by_domain.items():
        category = domain_names.get(domain_code, domain_code)
        all_criteria[category] = {}
        
        for criterion_name, specification in domain_criteria.items():
            all_criteria[category][criterion_name] = specification
    
    if assessment_type == 'comprehensive':
        return all_criteria
    
    # تصفية المعايير حسب نوع التقييم
    filtered_criteria = {}
    
    if assessment_type == 'leadership':
        # تقييم القيادة: يركز على الحوكمة والاستراتيجية
        leadership_domains = ['DG', 'PDP']
        for domain_code in leadership_domains:
            if domain_code in criteria_by_domain:
                category = domain_names.get(domain_code, domain_code)
                filtered_criteria[category] = {}
                for criterion_name, specification in criteria_by_domain[domain_code].items():
                    filtered_criteria[category][criterion_name] = specification
    
    elif assessment_type == 'transparency':
        # تقييم الشفافية: يركز على الكتالوج والتحليلات
        transparency_domains = ['DCM', 'BIA', 'OD', 'FOI']
        for domain_code in transparency_domains:
            if domain_code in criteria_by_domain:
                category = domain_names.get(domain_code, domain_code)
                filtered_criteria[category] = {}
                for criterion_name, specification in criteria_by_domain[domain_code].items():
                    filtered_criteria[category][criterion_name] = specification
    
    elif assessment_type == 'accountability':
        # تقييم المسؤولية: يركز على الجودة والعمليات
        accountability_domains = ['DQ', 'DO', 'RMD']
        for domain_code in accountability_domains:
            if domain_code in criteria_by_domain:
                category = domain_names.get(domain_code, domain_code)
                filtered_criteria[category] = {}
                for criterion_name, specification in criteria_by_domain[domain_code].items():
                    filtered_criteria[category][criterion_name] = specification
    
    elif assessment_type == 'compliance':
        # تقييم الامتثال: يركز على الحماية والأمان
        compliance_domains = ['PDP', 'DSP', 'DAM']
        for domain_code in compliance_domains:
            if domain_code in criteria_by_domain:
                category = domain_names.get(domain_code, domain_code)
                filtered_criteria[category] = {}
                for criterion_name, specification in criteria_by_domain[domain_code].items():
                    filtered_criteria[category][criterion_name] = specification
    
    elif assessment_type == 'data_management':
        # تقييم إدارة البيانات: يركز على جميع مجالات إدارة البيانات
        data_management_domains = ['DG', 'DCM', 'DQ', 'DO', 'DAM']
        for domain_code in data_management_domains:
            if domain_code in criteria_by_domain:
                category = domain_names.get(domain_code, domain_code)
                filtered_criteria[category] = {}
                for criterion_name, specification in criteria_by_domain[domain_code].items():
                    filtered_criteria[category][criterion_name] = specification
    
    else:
        # إذا لم يتم تحديد نوع، استخدم جميع المعايير
        filtered_criteria = all_criteria
    
    return filtered_criteria

def get_criteria_from_excel(assessment_type='comprehensive'):
    """قراءة المعايير من ملف JSON الفريد"""
    try:
        # استخدام المعايير الفريدة من ملف JSON
        criteria_by_domain = get_criteria_by_domain()
        
        # تحويل رمز المجال إلى اسم كامل
        domain_names = {
            'BIA': 'Business Intelligence and Analytics',
            'DAM': 'Data Architecture and Modelling',
            'DC': 'Data Classification',
            'DCM': 'Data Catalog and Metadata',
            'DG': 'Data Governance',
            'DO': 'Data Operations',
            'DQ': 'Data Quality',
            'DSI': 'Data Sharing and Interoperability',
            'DVR': 'Data Value Realization',
            'FOI': 'Freedom of Information',
            'MCM': 'Metadata and Content Management',
            'OD': 'Open Data',
            'PDP': 'Personal Data Protection',
            'RMD': 'Reference and Master Data',
            'SP': 'Special Projects',
            'DCL': 'Data Classification (Legacy)'
        }
        
        # تحويل البيانات إلى التنسيق المطلوب
        criteria = {}
        for domain_code, domain_criteria in criteria_by_domain.items():
            category = domain_names.get(domain_code, domain_code)
            criteria[category] = {}
            
            for criterion_name, specification in domain_criteria.items():
                criteria[category][criterion_name] = specification
        
        return criteria
    except Exception as e:
        print(f"Error reading JSON file: {e}")
        # في حالة الفشل، استخدم المعايير القديمة
        return get_filtered_criteria(assessment_type)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # طباعة للتصحيح
        print(f"محاولة تسجيل دخول: {username}")
        print(f"كلمة المرور المدخلة: {password}")
        
        user = User.query.filter_by(username=username).first()
        
        if user:
            print(f"تم العثور على المستخدم: {user.username}")
            print(f"كلمة المرور المخزنة: {user.password_hash}")
            
            # اختبار كلمة المرور
            is_valid = check_password_hash(user.password_hash, password)
            print(f"نتيجة التحقق من كلمة المرور: {is_valid}")
            
            if is_valid:
                print("كلمة المرور صحيحة - تسجيل الدخول...")
                login_user(user)
                flash('تم تسجيل الدخول بنجاح!', 'success')
                return redirect(url_for('dashboard'))
            else:
                print("كلمة المرور خاطئة")
                flash('كلمة المرور غير صحيحة', 'error')
        else:
            print("المستخدم غير موجود")
            flash('اسم المستخدم غير موجود', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        organization = request.form['organization']
        
        if User.query.filter_by(username=username).first():
            flash('اسم المستخدم موجود مسبقاً', 'error')
            return render_template('register.html')
        
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            organization=organization
        )
        db.session.add(user)
        db.session.commit()
        
        flash('تم التسجيل بنجاح', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    assessments = Assessment.query.filter_by(user_id=current_user.id).order_by(Assessment.assessment_date.desc()).limit(5).all()
    return render_template('dashboard.html', assessments=assessments)

@app.route('/statistics')
@login_required
def statistics():
    """صفحة الإحصائيات"""
    # إحصائيات التقييمات
    total_assessments = Assessment.query.filter_by(user_id=current_user.id).count()
    completed_assessments = Assessment.query.filter_by(user_id=current_user.id, status='completed').count()
    pending_assessments = Assessment.query.filter_by(user_id=current_user.id, status='pending').count()
    
    # متوسط النقاط
    completed_assessments_list = Assessment.query.filter_by(user_id=current_user.id, status='completed').all()
    if completed_assessments_list:
        avg_score = sum(a.total_score for a in completed_assessments_list) / len(completed_assessments_list)
        avg_percentage = sum(a.simple_percentage for a in completed_assessments_list) / len(completed_assessments_list)
    else:
        avg_score = 0
        avg_percentage = 0
    
    # تحليل مستويات الامتثال
    compliance_levels = {}
    for assessment in completed_assessments_list:
        level = assessment.compliance_level
        if level in compliance_levels:
            compliance_levels[level] += 1
        else:
            compliance_levels[level] = 1
    
    # إحصائيات المعايير
    stats = get_stats()
    
    return render_template('statistics.html', 
                         total_assessments=total_assessments,
                         completed_assessments=completed_assessments,
                         pending_assessments=pending_assessments,
                         avg_score=avg_score,
                         avg_percentage=avg_percentage,
                         compliance_levels=compliance_levels,
                         original_count=stats['original_count'],
                         unique_count=stats['unique_count'],
                         duplicates_removed=stats['duplicates_removed'])

@app.route('/assessment/new', methods=['GET', 'POST'])
@login_required
def new_assessment():
    if request.method == 'POST':
        try:
            organization_name = request.form['organization_name']
            assessment_type = request.form.get('assessment_type', 'comprehensive')  # نوع التقييم
            
            # التحقق من صحة البيانات
            if not organization_name or organization_name.strip() == '':
                flash('يرجى إدخال اسم المنظمة', 'error')
                return render_template('new_assessment.html')
            
            # إنشاء التقييم الجديد
            assessment = Assessment(
                user_id=current_user.id,
                organization_name=organization_name.strip(),
                assessment_type=assessment_type,  # إضافة نوع التقييم
                status='pending'
            )
            db.session.add(assessment)
            db.session.commit()
            
            flash(f'تم إنشاء تقييم جديد لـ {organization_name}', 'success')
            return redirect(url_for('assessment_form', assessment_id=assessment.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'حدث خطأ أثناء إنشاء التقييم: {str(e)}', 'error')
            return render_template('new_assessment.html')
    
    return render_template('new_assessment.html')

@app.route('/assessment/<int:assessment_id>', methods=['GET', 'POST'])
@login_required
def assessment_form(assessment_id):
    assessment = Assessment.query.get_or_404(assessment_id)
    
    if request.method == 'POST':
        total_score = 0
        max_possible_score = 0
        
        for category, criteria in get_filtered_criteria(assessment.assessment_type).items():
            for index, (criterion_name, description) in enumerate(criteria.items(), 1):
                # استخدام الترقيم الجديد: score_{category}_{index}
                score = int(request.form.get(f'score_{category}_{index}', 0))
                comments = request.form.get(f'comments_{category}_{index}', '')
                
                detail = AssessmentDetail(
                    assessment_id=assessment.id,
                    category=category,
                    criterion=criterion_name,
                    score=score,
                    max_score=5,
                    comments=comments
                )
                db.session.add(detail)
                total_score += score
                max_possible_score += 5
        
        # حساب مستوى الامتثال
        compliance_percentage = (total_score / max_possible_score) * 100
        if compliance_percentage >= 90:
            compliance_level = 'ممتاز'
        elif compliance_percentage >= 80:
            compliance_level = 'جيد جداً'
        elif compliance_percentage >= 70:
            compliance_level = 'جيد'
        elif compliance_percentage >= 60:
            compliance_level = 'مقبول'
        else:
            compliance_level = 'ضعيف'
        
        # حساب النتيجة المرجحة بناءً على أولويات المعايير
        weighted_score = 0
        total_weight = 0
        
        for detail in db.session.query(AssessmentDetail).filter_by(assessment_id=assessment.id).all():
            # تحديد الأولوية بناءً على معرف المعيار
            if detail.criterion.startswith(('DG.1.', 'DG.2.', 'DG.3.', 'DG.4.', 'PDP.1.', 'PDP.2.', 'DSP.1.', 'DSP.2.')):
                weight = 1.0  # P1 - أولوية عالية
            elif detail.criterion.startswith(('DG.5.', 'DG.6.', 'DG.7.', 'DG.8.', 'PDP.3.', 'PDP.4.', 'DSP.3.', 'DSP.4.')):
                weight = 0.8  # P2 - أولوية متوسطة
            else:
                weight = 0.6  # P3 - أولوية منخفضة
            
            weighted_score += detail.score * weight
            total_weight += detail.max_score * weight
        
        # حساب النسبة المئوية المرجحة
        if total_weight > 0:
            weighted_percentage = (weighted_score / total_weight) * 100
        else:
            weighted_percentage = 0
        
        # تحديد مستوى الامتثال بناءً على النتيجة المرجحة
        if weighted_percentage >= 90:
            compliance_level = 'ممتاز (Excellent)'
        elif weighted_percentage >= 80:
            compliance_level = 'جيد جداً (Very Good)'
        elif weighted_percentage >= 70:
            compliance_level = 'جيد (Good)'
        elif weighted_percentage >= 60:
            compliance_level = 'مقبول (Acceptable)'
        else:
            compliance_level = 'ضعيف (Weak)'
        
        # حساب النسبة المئوية البسيطة (بدون ترجيح)
        details = db.session.query(AssessmentDetail).filter_by(assessment_id=assessment.id).all()
        total_possible_score = len(details) * 5  # كل معيار له حد أقصى 5 نقاط
        simple_percentage = (sum(detail.score for detail in details) / total_possible_score) * 100
        
        assessment.total_score = weighted_score
        assessment.compliance_level = compliance_level
        assessment.status = 'completed'
        # إضافة النسبة المئوية البسيطة كحقل إضافي
        assessment.simple_percentage = simple_percentage
        
        db.session.commit()
        
        flash('تم حفظ التقييم بنجاح', 'success')
        return redirect(url_for('assessment_report', assessment_id=assessment.id))
    
    # قراءة المعايير المصفاة حسب نوع التقييم
    criteria = get_filtered_criteria(assessment.assessment_type)
    total_criteria_count = sum(len(criteria_list) for criteria_list in criteria.values())
    
    # استخدام العدد الأصلي للتقارير العامة
    stats = get_stats()
    
    return render_template('assessment_form.html', 
                         assessment=assessment, 
                         criteria=criteria,
                         total_criteria_count=total_criteria_count,
                         original_count=stats['original_count'],
                         unique_count=stats['unique_count'])

@app.route('/assessment/<int:assessment_id>/report')
@login_required
def assessment_report(assessment_id):
    assessment = Assessment.query.get_or_404(assessment_id)
    details = AssessmentDetail.query.filter_by(assessment_id=assessment_id).all()
    
    # تحليل نقاط القوة والضعف
    strengths = []
    weaknesses = []
    critical_issues = []
    
    for detail in details:
        # تحديد الأولوية بناءً على معرف المعيار
        if detail.criterion.startswith(('DG.1.', 'DG.2.', 'DG.3.', 'DG.4.', 'PDP.1.', 'PDP.2.', 'DSP.1.', 'DSP.2.')):
            priority = 'P1'
            weight = 1.0
        elif detail.criterion.startswith(('DG.5.', 'DG.6.', 'DG.7.', 'DG.8.', 'PDP.3.', 'PDP.4.', 'DSP.3.', 'DSP.4.')):
            priority = 'P2'
            weight = 0.8
        else:
            priority = 'P3'
            weight = 0.6
        
        # تحليل النتائج
        if detail.score >= 4:
            strengths.append({
                'criterion': detail.criterion,
                'score': detail.score,
                'priority': priority,
                'comments': detail.comments
            })
        elif detail.score <= 2:
            if priority == 'P1':
                critical_issues.append({
                    'criterion': detail.criterion,
                    'score': detail.score,
                    'priority': priority,
                    'comments': detail.comments
                })
            else:
                weaknesses.append({
                    'criterion': detail.criterion,
                    'score': detail.score,
                    'priority': priority,
                    'comments': detail.comments
                })
        else:
            weaknesses.append({
                'criterion': detail.criterion,
                'score': detail.score,
                'priority': priority,
                'comments': detail.comments
            })
    
    # إنشاء الرسوم البيانية
    categories = {}
    for detail in details:
        if detail.category not in categories:
            categories[detail.category] = []
        categories[detail.category].append(detail.score)
    
    category_avg = {cat: sum(scores)/len(scores) for cat, scores in categories.items()}
    
    # رسم بياني للفئات
    fig = go.Figure(data=[
        go.Bar(
            x=list(category_avg.keys()),
            y=list(category_avg.values()),
            marker_color='lightblue'
        )
    ])
    fig.update_layout(
        title='متوسط التقييم حسب الفئات',
        xaxis_title='الفئات',
        yaxis_title='متوسط التقييم',
        height=400
    )
    
    chart_json = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)
    
    return render_template('assessment_report.html', 
                         assessment=assessment, 
                         details=details, 
                         chart_json=chart_json,
                         strengths=strengths,
                         weaknesses=weaknesses,
                         critical_issues=critical_issues)

@app.route('/assessment/<int:assessment_id>/download')
@login_required
def download_report(assessment_id):
    assessment = Assessment.query.get_or_404(assessment_id)
    if assessment.user_id != current_user.id:
        abort(403)
    
    details = AssessmentDetail.query.filter_by(assessment_id=assessment_id).all()
    
    # تحليل البيانات
    strengths = []
    weaknesses = []
    critical_issues = []
    
    for detail in details:
        # تحديد الأولوية بناءً على معرف المعيار
        if detail.criterion.startswith(('DG.1.', 'DG.2.', 'DG.3.', 'DG.4.', 'PDP.1.', 'PDP.2.', 'DSP.1.', 'DSP.2.')):
            priority = 'P1'
        elif detail.criterion.startswith(('DG.5.', 'DG.6.', 'DG.7.', 'DG.8.', 'PDP.3.', 'PDP.4.', 'DSP.3.', 'DSP.4.')):
            priority = 'P2'
        else:
            priority = 'P3'
        
        if detail.score >= 4:
            strengths.append({
                'criterion': detail.criterion,
                'score': detail.score,
                'priority': priority,
                'comments': detail.comments
            })
        elif detail.score <= 3:
            weaknesses.append({
                'criterion': detail.criterion,
                'score': detail.score,
                'priority': priority,
                'comments': detail.comments
            })
            # القضايا الحرجة هي P1 مع نقاط <= 2
            if priority == 'P1' and detail.score <= 2:
                critical_issues.append({
                    'criterion': detail.criterion,
                    'score': detail.score,
                    'priority': priority,
                    'comments': detail.comments
                })
    
    # إنشاء تقرير HTML مع دعم كامل للغة العربية
    html_content = create_html_report(assessment, details, strengths, weaknesses, critical_issues)
    
    # تحويل HTML إلى PDF باستخدام WeasyPrint
    try:
        buffer = BytesIO()
        html_doc = HTML(string=html_content)
        html_doc.write_pdf(buffer)
        buffer.seek(0)
        
        return send_file(
            buffer,
            as_attachment=True,
            download_name=f'NDMO_Assessment_Report_{assessment.organization_name}_{assessment.assessment_date.strftime("%Y%m%d")}.pdf',
            mimetype='application/pdf'
        )
    except Exception as e:
        print(f"Error generating PDF with WeasyPrint: {e}")
        # في حالة فشل WeasyPrint، استخدم ReportLab كبديل
        return generate_reportlab_pdf(assessment, details, strengths, weaknesses, critical_issues)

def generate_reportlab_pdf(assessment, details, strengths, weaknesses, critical_issues):
    """إنشاء تقرير PDF باستخدام ReportLab كبديل"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    
    # استخدام خط يدعم اللغة العربية
    try:
        arabic_font_paths = [
            '/System/Library/Fonts/SFArabic.ttf',
            '/System/Library/Fonts/SFArabicRounded.ttf',
            '/System/Library/Fonts/Arial.ttf',
            '/System/Library/Fonts/Helvetica.ttf',
            '/Library/Fonts/Arial.ttf'
        ]
        
        font_registered = False
        for font_path in arabic_font_paths:
            if os.path.exists(font_path):
                try:
                    pdfmetrics.registerFont(TTFont('Arabic', font_path))
                    font_registered = True
                    break
                except:
                    continue
    except:
        pass
    
    # إنشاء أنماط مخصصة
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=20,
        spaceAfter=30,
        alignment=1,
        textColor=colors.darkblue,
        fontName='Arabic' if 'Arabic' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        spaceAfter=15,
        textColor=colors.darkblue,
        fontName='Arabic' if 'Arabic' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6,
        fontName='Arabic' if 'Arabic' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'
    )
    
    # العنوان الرئيسي
    story.append(Paragraph(process_arabic_text('تقرير تقييم الحوكمة والتقييم الشامل'), title_style))
    story.append(Paragraph(process_arabic_text('نظام إدارة البيانات الوطني (NDMO)'), heading_style))
    story.append(Spacer(1, 20))
    
    # معلومات التقييم
    story.append(Paragraph(process_arabic_text('معلومات التقييم'), heading_style))
    story.append(Paragraph(process_arabic_text(f'اسم المنظمة: {assessment.organization_name}'), normal_style))
    story.append(Paragraph(process_arabic_text(f'تاريخ التقييم: {assessment.assessment_date.strftime("%Y-%m-%d")}'), normal_style))
    story.append(Paragraph(process_arabic_text(f'إجمالي النقاط المرجحة: {assessment.total_score:.2f}'), normal_style))
    story.append(Paragraph(process_arabic_text(f'مستوى الامتثال: {assessment.compliance_level}'), normal_style))
    story.append(Spacer(1, 20))
    
    # ملخص النتائج
    story.append(Paragraph(process_arabic_text('ملخص النتائج'), heading_style))
    story.append(Paragraph(process_arabic_text(f'عدد المعايير المقيّمة: {len(details)}'), normal_style))
    story.append(Paragraph(process_arabic_text(f'نقاط القوة: {len(strengths)} معيار'), normal_style))
    story.append(Paragraph(process_arabic_text(f'مجالات التحسين: {len(weaknesses)} معيار'), normal_style))
    if critical_issues:
        story.append(Paragraph(process_arabic_text(f'القضايا الحرجة: {len(critical_issues)} معيار'), normal_style))
    story.append(Spacer(1, 20))
    
    # القضايا الحرجة
    if critical_issues:
        story.append(Paragraph(process_arabic_text('القضايا الحرجة (P1) - تتطلب معالجة فورية'), heading_style))
        critical_data = [[process_arabic_text('المعيار'), process_arabic_text('النقاط'), process_arabic_text('الأولوية'), process_arabic_text('التعليقات')]]
        for issue in critical_issues:
            critical_data.append([
                issue['criterion'],
                str(issue['score']),
                issue['priority'],
                process_arabic_text(issue['comments'] or 'لا توجد تعليقات')
            ])
        
        critical_table = Table(critical_data)
        critical_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.red),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightcoral),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(critical_table)
        story.append(Spacer(1, 20))
    
    # نقاط القوة
    if strengths:
        story.append(Paragraph(process_arabic_text('نقاط القوة'), heading_style))
        strengths_data = [[process_arabic_text('المعيار'), process_arabic_text('النقاط'), process_arabic_text('الأولوية')]]
        for strength in strengths[:10]:  # أول 10 نقاط قوة
            strengths_data.append([
                strength['criterion'],
                str(strength['score']),
                strength['priority']
            ])
        
        strengths_table = Table(strengths_data)
        strengths_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.green),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightgreen),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(strengths_table)
        story.append(Spacer(1, 20))
    
    # مجالات التحسين
    if weaknesses:
        story.append(Paragraph(process_arabic_text('مجالات التحسين'), heading_style))
        weaknesses_data = [[process_arabic_text('المعيار'), process_arabic_text('النقاط'), process_arabic_text('الأولوية')]]
        for weakness in weaknesses[:10]:  # أول 10 مجالات تحسين
            weaknesses_data.append([
                weakness['criterion'],
                str(weakness['score']),
                weakness['priority']
            ])
        
        weaknesses_table = Table(weaknesses_data)
        weaknesses_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.orange),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightyellow),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(weaknesses_table)
        story.append(Spacer(1, 20))
    
    # التوصيات
    story.append(Paragraph(process_arabic_text('التوصيات والخطوات التالية'), heading_style))
    
    if critical_issues:
        story.append(Paragraph(process_arabic_text('أولوية عالية (P1):'), normal_style))
        story.append(Paragraph(process_arabic_text('• معالجة القضايا الحرجة فوراً'), normal_style))
        story.append(Paragraph(process_arabic_text('• تطوير استراتيجية شاملة لإدارة البيانات'), normal_style))
        story.append(Paragraph(process_arabic_text('• تعيين المسؤولين المطلوبين'), normal_style))
        story.append(Paragraph(process_arabic_text('• تطوير السياسات والإجراءات'), normal_style))
        story.append(Spacer(1, 10))
    
    story.append(Paragraph(process_arabic_text('أولوية متوسطة (P2):'), normal_style))
    story.append(Paragraph(process_arabic_text('• تحسين جودة البيانات'), normal_style))
    story.append(Paragraph(process_arabic_text('• تطوير كتالوج البيانات'), normal_style))
    story.append(Paragraph(process_arabic_text('• تحسين عمليات البيانات'), normal_style))
    story.append(Paragraph(process_arabic_text('• تعزيز حماية البيانات الشخصية'), normal_style))
    story.append(Spacer(1, 20))
    
    # تفاصيل التقييم الكاملة
    story.append(Paragraph(process_arabic_text('تفاصيل التقييم الكاملة'), heading_style))
    data = [[process_arabic_text('الفئة'), process_arabic_text('المعيار'), process_arabic_text('النقاط'), process_arabic_text('الحد الأقصى'), process_arabic_text('النسبة %')]]
    for detail in details:
        percentage = (detail.score / detail.max_score) * 100
        data.append([
            process_arabic_text(detail.category),
            detail.criterion,
            str(detail.score),
            str(detail.max_score),
            f"{percentage:.1f}%"
        ])
    
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.lightblue),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(table)
    story.append(Spacer(1, 20))
    
    # خاتمة
    story.append(Paragraph(process_arabic_text('خاتمة'), heading_style))
    story.append(Paragraph(process_arabic_text('هذا التقرير يقدم تقييماً شاملاً لوضع المنظمة في مجال إدارة البيانات والامتثال لمعايير NDMO. يوصى باتباع التوصيات المذكورة أعلاه لتحسين مستوى الامتثال وتحقيق أفضل الممارسات في إدارة البيانات.'), normal_style))
    
    doc.build(story)
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'NDMO_Assessment_Report_{assessment.organization_name}_{assessment.assessment_date.strftime("%Y%m%d")}.pdf',
        mimetype='application/pdf'
    )

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/create-test-user')
def create_test_user():
    """إنشاء مستخدم مؤقت للاختبار"""
    try:
        # حذف المستخدم المؤقت إذا كان موجوداً
        existing_user = User.query.filter_by(username='admin').first()
        if existing_user:
            db.session.delete(existing_user)
            db.session.commit()
        
        # إنشاء مستخدم جديد بكلمة مرور بسيطة
        password = '123456'
        password_hash = generate_password_hash(password)
        
        print(f"إنشاء مستخدم جديد:")
        print(f"Username: admin")
        print(f"Password: {password}")
        print(f"Password Hash: {password_hash}")
        
        test_user = User(
            username='admin',
            email='admin@test.com',
            password_hash=password_hash,
            organization='منظمة تجريبية',
            role='admin'
        )
        db.session.add(test_user)
        db.session.commit()
        
        # اختبار كلمة المرور مباشرة
        test_check = check_password_hash(password_hash, password)
        print(f"اختبار كلمة المرور: {test_check}")
        
        flash('تم إنشاء المستخدم المؤقت بنجاح!', 'success')
        
        # تسجيل دخول مباشر للاختبار
        login_user(test_user)
        flash('تم تسجيل الدخول تلقائياً!', 'success')
        return redirect(url_for('dashboard'))
    except Exception as e:
        print(f"خطأ في إنشاء المستخدم: {str(e)}")
        flash(f'حدث خطأ: {str(e)}', 'error')
        return redirect(url_for('login'))

@app.route('/auto-login')
def auto_login():
    """تسجيل دخول تلقائي للاختبار"""
    try:
        user = User.query.filter_by(username='admin').first()
        if user:
            login_user(user)
            flash('تم تسجيل الدخول تلقائياً!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('المستخدم غير موجود، سيتم إنشاؤه تلقائياً', 'warning')
            return redirect(url_for('create_test_user'))
    except Exception as e:
        flash(f'حدث خطأ: {str(e)}', 'error')
        return redirect(url_for('login'))

@app.route('/download-all-reports')
@login_required
def download_all_reports():
    """تحميل جميع التقارير كملف ZIP"""
    from zipfile import ZipFile
    from io import BytesIO
    import os
    
    # الحصول على جميع التقييمات المكتملة
    completed_assessments = Assessment.query.filter_by(user_id=current_user.id, status='completed').all()
    
    if not completed_assessments:
        flash('لا توجد تقارير مكتملة للتحميل', 'warning')
        return redirect(url_for('dashboard'))
    
    # إنشاء ملف ZIP
    zip_buffer = BytesIO()
    
    with ZipFile(zip_buffer, 'w') as zip_file:
        for assessment in completed_assessments:
            try:
                # الحصول على تفاصيل التقييم
                details = AssessmentDetail.query.filter_by(assessment_id=assessment.id).all()
                
                # تحليل البيانات
                strengths = []
                weaknesses = []
                critical_issues = []
                
                for detail in details:
                    if detail.criterion.startswith(('DG.1.', 'DG.2.', 'DG.3.', 'DG.4.', 'PDP.1.', 'PDP.2.', 'DSP.1.', 'DSP.2.')):
                        priority = 'P1'
                    elif detail.criterion.startswith(('DG.5.', 'DG.6.', 'DG.7.', 'DG.8.', 'PDP.3.', 'PDP.4.', 'DSP.3.', 'DSP.4.')):
                        priority = 'P2'
                    else:
                        priority = 'P3'
                    
                    if detail.score >= 4:
                        strengths.append({
                            'criterion': detail.criterion,
                            'score': detail.score,
                            'priority': priority,
                            'comments': detail.comments
                        })
                    elif detail.score <= 3:
                        weaknesses.append({
                            'criterion': detail.criterion,
                            'score': detail.score,
                            'priority': priority,
                            'comments': detail.comments
                        })
                        if priority == 'P1' and detail.score <= 2:
                            critical_issues.append({
                                'criterion': detail.criterion,
                                'score': detail.score,
                                'priority': priority,
                                'comments': detail.comments
                            })
                
                # إنشاء HTML للتقرير
                html_content = create_html_report(assessment, details, strengths, weaknesses, critical_issues)
                
                # تحويل HTML إلى PDF
                try:
                    pdf_buffer = BytesIO()
                    html_doc = HTML(string=html_content)
                    html_doc.write_pdf(pdf_buffer)
                    pdf_buffer.seek(0)
                    
                    # إضافة PDF إلى ZIP
                    filename = f'NDMO_Report_{assessment.organization_name}_{assessment.assessment_date.strftime("%Y%m%d")}.pdf'
                    zip_file.writestr(filename, pdf_buffer.getvalue())
                    
                except Exception as e:
                    print(f"Error generating PDF for assessment {assessment.id}: {e}")
                    continue
                    
            except Exception as e:
                print(f"Error processing assessment {assessment.id}: {e}")
                continue
    
    zip_buffer.seek(0)
    
    return send_file(
        zip_buffer,
        as_attachment=True,
        download_name=f'NDMO_All_Reports_{current_user.username}_{datetime.now().strftime("%Y%m%d")}.zip',
        mimetype='application/zip'
    )

@app.route('/assessment/<int:assessment_id>/delete', methods=['POST'])
@login_required
def delete_assessment(assessment_id):
    """حذف التقييم"""
    assessment = Assessment.query.get_or_404(assessment_id)
    
    # التحقق من أن المستخدم يملك التقييم
    if assessment.user_id != current_user.id:
        abort(403)
    
    try:
        # حذف تفاصيل التقييم أولاً
        AssessmentDetail.query.filter_by(assessment_id=assessment_id).delete()
        
        # حذف التقييم
        db.session.delete(assessment)
        db.session.commit()
        
        flash('تم حذف التقييم بنجاح', 'success')
    except Exception as e:
        db.session.rollback()
        flash('حدث خطأ أثناء حذف التقييم', 'error')
        print(f"Error deleting assessment: {e}")
    
    return redirect(url_for('dashboard'))

@app.route('/download-excel-template')
@login_required
def download_excel_template():
    """تحميل ملف Excel الموجود"""
    try:
        # مسار الملف الموجود
        file_path = 'ndmo_interactive_enhanced.xlsx'
        
        # التحقق من وجود الملف
        if not os.path.exists(file_path):
            flash('الملف غير موجود', 'error')
            return redirect(url_for('dashboard'))
        
        return send_file(
            file_path,
            as_attachment=True,
            download_name='ndmo_interactive_enhanced.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        
    except Exception as e:
        flash('حدث خطأ أثناء تحميل الملف', 'error')
        print(f"Error downloading file: {e}")
        return redirect(url_for('dashboard'))

if __name__ == '__main__':
    with app.app_context():
        db.drop_all()
        db.create_all()
        
        # إنشاء مستخدم تجريبي
        test_user = User.query.filter_by(username='admin').first()
        if not test_user:
            test_user = User(username='admin', email='admin@test.com')
            test_user.set_password('admin123')
            db.session.add(test_user)
            db.session.commit()
        
        # إنشاء تقييم تجريبي
        test_assessment = Assessment.query.filter_by(organization_name='مؤسسة تجريبية').first()
        if not test_assessment:
            test_assessment = Assessment(
                organization_name='مؤسسة تجريبية',
                assessment_date=datetime.now(),
                total_score=85.5,
                simple_percentage=75.0,
                assessment_type='comprehensive',
                user_id=test_user.id
            )
            db.session.add(test_assessment)
            db.session.commit()
    
    app.run(debug=True, port=8084) 