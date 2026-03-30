"""
Flask Routes - Dashboard, CRUD Operations, and ML Prediction APIs
"""
from flask import Blueprint, render_template, request, jsonify
from models.database import db, Athlete, Event, Injury, TalentMetric, InjuryRiskAssessment
from ml.ml_models import InjuryRiskModel, TalentIdentificationModel
from datetime import datetime, timedelta
from sqlalchemy import func
import os

# Create blueprints
main_bp = Blueprint('main', __name__)
api_bp = Blueprint('api', __name__)

# Initialize ML models
injury_risk_model = InjuryRiskModel()
talent_model = TalentIdentificationModel()


# ==================== MAIN ROUTES ====================

@main_bp.route('/')
def dashboard():
    """Main dashboard view"""
    try:
        # Fetch statistics
        total_athletes = db.session.query(func.count(Athlete.id)).scalar() or 0
        total_events = db.session.query(func.count(Event.id)).scalar() or 0
        total_injuries = db.session.query(func.count(Injury.id)).scalar() or 0
        
        # Get recent events
        recent_events = Event.query.order_by(Event.date.desc()).limit(5).all()
        
        # Get sports breakdown
        sports_count = db.session.query(
            Athlete.sport,
            func.count(Athlete.id)
        ).group_by(Athlete.sport).all()
        
        # Get injury trends (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_injury_count = db.session.query(func.count(Injury.id)).filter(
            Injury.date_occurred >= thirty_days_ago
        ).scalar() or 0
        
        # Get top performers
        top_performers = Athlete.query.order_by(Athlete.performance_score.desc()).limit(5).all()
        
        context = {
            'total_athletes': total_athletes,
            'total_events': total_events,
            'total_injuries': total_injuries,
            'recent_injury_count': recent_injury_count,
            'recent_events': recent_events,
            'sports_count': sports_count,
            'top_performers': top_performers
        }
        
        return render_template('dashboard.html', **context)
    except Exception as e:
        print(f"Error: {e}")
        return render_template('dashboard.html', error=str(e))


@main_bp.route('/athletes')
def athletes_list():
    """View all athletes"""
    try:
        page = request.args.get('page', 1, type=int)
        athletes = Athlete.query.paginate(page=page, per_page=20)
        return render_template('athletes.html', athletes=athletes)
    except Exception as e:
        return render_template('athletes.html', error=str(e))


@main_bp.route('/athlete/<int:athlete_id>')
def athlete_detail(athlete_id):
    """View athlete detail and health metrics"""
    try:
        athlete = Athlete.query.get_or_404(athlete_id)
        injuries = Injury.query.filter_by(athlete_id=athlete_id).order_by(Injury.date_occurred.desc()).all()
        talent_metrics = TalentMetric.query.filter_by(athlete_id=athlete_id).order_by(TalentMetric.assessment_date.desc()).all()
        risk_assessments = InjuryRiskAssessment.query.filter_by(athlete_id=athlete_id).order_by(InjuryRiskAssessment.assessment_date.desc()).limit(5).all()
        
        return render_template('athlete_detail.html', 
                             athlete=athlete, 
                             injuries=injuries,
                             talent_metrics=talent_metrics,
                             risk_assessments=risk_assessments)
    except Exception as e:
        return render_template('athlete_detail.html', error=str(e))


@main_bp.route('/analytics')
def analytics():
    """Predictive analytics dashboard"""
    try:
        # Get all athletes for analysis
        athletes = Athlete.query.all()
        
        # Get talent metrics summary
        talent_summary = db.session.query(
            TalentMetric.athlete_id,
            func.max(TalentMetric.talent_potential)
        ).group_by(TalentMetric.athlete_id).all()
        
        # Get risk assessments summary
        risk_summary = db.session.query(
            InjuryRiskAssessment.athlete_id,
            func.max(InjuryRiskAssessment.injury_risk_score)
        ).group_by(InjuryRiskAssessment.athlete_id).all()
        
        return render_template('analytics.html', 
                             athletes=athletes,
                             talent_summary=talent_summary,
                             risk_summary=risk_summary)
    except Exception as e:
        return render_template('analytics.html', error=str(e))


@main_bp.route('/events')
def events_list():
    """View all events"""
    try:
        page = request.args.get('page', 1, type=int)
        events = Event.query.order_by(Event.date.desc()).paginate(page=page, per_page=20)
        return render_template('events.html', events=events)
    except Exception as e:
        return render_template('events.html', error=str(e))


# ==================== API ROUTES (JSON) ====================

@api_bp.route('/athletes', methods=['GET'])
def get_athletes():
    """Get all athletes as JSON"""
    try:
        athletes = Athlete.query.all()
        return jsonify([athlete.to_dict() for athlete in athletes])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/athletes', methods=['POST'])
def create_athlete():
    """Create new athlete"""
    try:
        data = request.json
        
        athlete = Athlete(
            name=data.get('name'),
            registration_number=data.get('registration_number'),
            age=data.get('age'),
            sport=data.get('sport'),
            height_cm=data.get('height_cm'),
            weight_kg=data.get('weight_kg'),
            performance_score=data.get('performance_score', 50.0),
            training_hours_pw=data.get('training_hours_pw', 10.0),
            sleep_hours=data.get('sleep_hours', 7.0)
        )
        
        db.session.add(athlete)
        db.session.commit()
        
        return jsonify({
            'message': 'Athlete created successfully',
            'athlete': athlete.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/athletes/<int:athlete_id>', methods=['GET'])
def get_athlete(athlete_id):
    """Get specific athlete"""
    try:
        athlete = Athlete.query.get_or_404(athlete_id)
        return jsonify(athlete.to_dict())
    except Exception as e:
        return jsonify({'error': str(e)}), 404


@api_bp.route('/athletes/<int:athlete_id>', methods=['PUT'])
def update_athlete(athlete_id):
    """Update athlete"""
    try:
        athlete = Athlete.query.get_or_404(athlete_id)
        data = request.json
        
        athlete.name = data.get('name', athlete.name)
        athlete.age = data.get('age', athlete.age)
        athlete.sport = data.get('sport', athlete.sport)
        athlete.height_cm = data.get('height_cm', athlete.height_cm)
        athlete.weight_kg = data.get('weight_kg', athlete.weight_kg)
        athlete.performance_score = data.get('performance_score', athlete.performance_score)
        athlete.training_hours_pw = data.get('training_hours_pw', athlete.training_hours_pw)
        athlete.sleep_hours = data.get('sleep_hours', athlete.sleep_hours)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Athlete updated successfully',
            'athlete': athlete.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/athletes/<int:athlete_id>', methods=['DELETE'])
def delete_athlete(athlete_id):
    """Delete athlete"""
    try:
        athlete = Athlete.query.get_or_404(athlete_id)
        db.session.delete(athlete)
        db.session.commit()
        return jsonify({'message': 'Athlete deleted successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


# ==================== ML PREDICTION APIs ====================

@api_bp.route('/predict/injury-risk', methods=['POST'])
def predict_injury_risk():
    """
    Predict injury risk for an athlete
    Body: {athlete_id, training_hours_pw, prev_injuries, sleep_hours}
    """
    try:
        data = request.json
        athlete_id = data.get('athlete_id')
        
        # Get risk prediction
        risk_score, risk_category, confidence = injury_risk_model.predict(
            training_hours=data.get('training_hours_pw'),
            prev_injuries=data.get('prev_injuries'),
            sleep_hours=data.get('sleep_hours')
        )
        
        # Save assessment to database
        assessment = InjuryRiskAssessment(
            athlete_id=athlete_id,
            training_hours_pw=data.get('training_hours_pw'),
            prev_injuries=data.get('prev_injuries'),
            sleep_hours=data.get('sleep_hours'),
            injury_risk_score=risk_score,
            risk_category=risk_category,
            model_confidence=confidence
        )
        
        db.session.add(assessment)
        db.session.commit()
        
        return jsonify({
            'athlete_id': athlete_id,
            'injury_risk_score': round(risk_score, 3),
            'risk_category': risk_category,
            'model_confidence': round(confidence, 3),
            'recommendation': get_injury_recommendation(risk_category)
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/predict/talent-potential', methods=['POST'])
def predict_talent_potential():
    """
    Predict talent potential for an athlete
    Body: {athlete_id, performance_score, age, speed_score, strength_score, endurance_score, agility_score, technique_score}
    """
    try:
        data = request.json
        athlete_id = data.get('athlete_id')
        
        # Get talent prediction
        talent_score, talent_category, confidence = talent_model.predict(
            performance_score=data.get('performance_score'),
            age=data.get('age')
        )
        
        # Save talent metric to database
        metric = TalentMetric(
            athlete_id=athlete_id,
            speed_score=data.get('speed_score'),
            strength_score=data.get('strength_score'),
            endurance_score=data.get('endurance_score'),
            agility_score=data.get('agility_score'),
            technique_score=data.get('technique_score'),
            talent_potential=talent_score,
            model_confidence=confidence
        )
        
        db.session.add(metric)
        db.session.commit()
        
        return jsonify({
            'athlete_id': athlete_id,
            'talent_potential': round(talent_score, 1),
            'talent_category': talent_category,
            'model_confidence': round(confidence, 3),
            'recommendation': get_talent_recommendation(talent_category)
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/injuries', methods=['GET'])
def get_injuries():
    """Get all injuries"""
    try:
        injuries = Injury.query.all()
        return jsonify([injury.to_dict() for injury in injuries])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/injuries', methods=['POST'])
def log_injury():
    """Log new injury"""
    try:
        data = request.json
        
        injury = Injury(
            athlete_id=data.get('athlete_id'),
            injury_type=data.get('injury_type'),
            severity=data.get('severity'),
            date_occurred=datetime.fromisoformat(data.get('date_occurred')) if data.get('date_occurred') else datetime.utcnow(),
            recovery_duration_days=data.get('recovery_duration_days'),
            notes=data.get('notes')
        )
        
        db.session.add(injury)
        db.session.commit()
        
        return jsonify({
            'message': 'Injury logged successfully',
            'injury': injury.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/events', methods=['GET'])
def get_events():
    """Get all events"""
    try:
        events = Event.query.all()
        return jsonify([event.to_dict() for event in events])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/events', methods=['POST'])
def create_event():
    """Create new event"""
    try:
        data = request.json
        
        event = Event(
            event_name=data.get('event_name'),
            event_type=data.get('event_type'),
            date=datetime.fromisoformat(data.get('date')),
            location=data.get('location'),
            description=data.get('description')
        )
        
        db.session.add(event)
        db.session.commit()
        
        return jsonify({
            'message': 'Event created successfully',
            'event': event.to_dict()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@api_bp.route('/dashboard-stats', methods=['GET'])
def get_dashboard_stats():
    """Get dashboard statistics"""
    try:
        total_athletes = db.session.query(func.count(Athlete.id)).scalar() or 0
        total_events = db.session.query(func.count(Event.id)).scalar() or 0
        total_injuries = db.session.query(func.count(Injury.id)).scalar() or 0
        
        # Injuries in last 30 days
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_injuries = db.session.query(func.count(Injury.id)).filter(
            Injury.date_occurred >= thirty_days_ago
        ).scalar() or 0
        
        # Sports distribution
        sports = db.session.query(
            Athlete.sport,
            func.count(Athlete.id).label('count')
        ).group_by(Athlete.sport).all()
        
        # High risk athletes
        high_risk = db.session.query(
            func.count(InjuryRiskAssessment.id)
        ).filter(
            InjuryRiskAssessment.risk_category == 'high'
        ).scalar() or 0
        
        # High potential athletes
        high_potential = db.session.query(
            func.count(TalentMetric.id)
        ).filter(
            TalentMetric.talent_potential >= 67
        ).scalar() or 0
        
        return jsonify({
            'total_athletes': total_athletes,
            'total_events': total_events,
            'total_injuries': total_injuries,
            'recent_injuries': recent_injuries,
            'high_risk_athletes': high_risk,
            'high_potential_athletes': high_potential,
            'sports_distribution': [
                {'sport': s[0], 'count': s[1]} for s in sports
            ]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== HELPER FUNCTIONS ====================

def get_injury_recommendation(risk_category):
    """Generate injury prevention recommendation"""
    recommendations = {
        'low': '✅ Low injury risk. Continue current training regimen with regular monitoring.',
        'medium': '⚠️ Moderate injury risk. Consider increasing rest days and sleep hours.',
        'high': '🚨 High injury risk. Recommend immediate intervention - reduce training intensity and increase recovery time.'
    }
    return recommendations.get(risk_category, 'Monitor athlete closely.')


def get_talent_recommendation(talent_category):
    """Generate talent development recommendation"""
    recommendations = {
        'developing': '📈 Developing talent. Focus on skill refinement and consistency.',
        'promising': '⭐ Promising athlete. Recommend increased competition opportunities.',
        'elite': '🏆 Elite potential. Consider for advanced training programs and representation.'
    }
    return recommendations.get(talent_category, 'Continue performance tracking.')
