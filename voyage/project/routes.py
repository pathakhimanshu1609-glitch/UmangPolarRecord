import os
import secrets
from functools import wraps
from datetime import datetime
from werkzeug.utils import secure_filename

from project import app, bcrypt, db, allowed_file
from flask import flash, redirect, render_template, url_for, abort, request, send_from_directory
from flask_login import login_required, login_user, current_user, logout_user
from project.forms import LoginForm
from project.models import Admin, Expedition, Asset, ContentDraft, HomeFeed, Publication, InstitutionalActivity, InstitutionalActivityImage
from project.ai_helper import generate_content, extract_text_from_pdf, describe_dataset, generate_home_feed_items, generate_plain_explanation

REGIONS = [
    {'value': 'antarctic', 'label': 'Antarctic'},
    {'value': 'arctic', 'label': 'Arctic'},
    {'value': 'southern_ocean', 'label': 'Southern Ocean'},
    {'value': 'himalayan', 'label': 'Himalayan'},
]

PHOTO_VIDEO_CATEGORIES = [
    {'value': 'wildlife', 'label': 'Wildlife & Ecosystems'},
    {'value': 'station_life', 'label': 'Station Life'},
    {'value': 'field_work', 'label': 'Field Work & Instruments'},
    {'value': 'science_in_action', 'label': 'Science in Action'},
    {'value': 'Auroras', 'label': 'Auroras'},
    {'value': 'team', 'label': 'Expedition Teams'},
    {'value': 'transport', 'label': 'Ships, Aircraft & Transport'},
]

ACTIVITY_TYPES = [
    {'value': 'annual_report', 'label': 'Annual Report'},
    {'value': 'news_release', 'label': 'News Release'},
    {'value': 'lecture', 'label': 'Public Lecture / Exhibition'},
    {'value': 'workshop', 'label': 'Workshop / Conference'},
    {'value': 'school_outreach', 'label': 'School Outreach'},
]

DATASET_CATEGORIES_MAP = {
    'atmosphere': {
        'value': 'atmosphere',
        'label': 'Atmosphere',
        'image': 'https://images.unsplash.com/photo-1534088568595-a066f410bcda?auto=format&fit=crop&w=600&q=80',
        'description': 'Atmospheric temperature, chemistry, pressure, radiation, clouds, and winds.',
        'subcategories': [
            {'value': 'altitude', 'label': 'Altitude'},
            {'value': 'atmospheric_chemistry', 'label': 'Atmospheric Chemistry'},
            {'value': 'atmospheric_electricity', 'label': 'Atmospheric Electricity'},
            {'value': 'atmospheric_phenomena', 'label': 'Atmospheric Phenomena'},
            {'value': 'atmospheric_pressure', 'label': 'Atmospheric Pressure'},
            {'value': 'atmospheric_radiation', 'label': 'Atmospheric Radiation'},
            {'value': 'atmospheric_temperature', 'label': 'Atmospheric Temperature'},
            {'value': 'atmospheric_water_vapor', 'label': 'Atmospheric Water Vapor'},
            {'value': 'atmospheric_winds', 'label': 'Atmospheric Winds'},
            {'value': 'clouds', 'label': 'Clouds'},
            {'value': 'precipitation', 'label': 'Precipitation'},
            {'value': 'atmospheric_ozone', 'label': 'Atmospheric Ozone'},
            {'value': 'ionosphere', 'label': 'Ionosphere'}
        ]
    },
    'agriculture': {
        'value': 'agriculture',
        'label': 'Agriculture',
        'image': 'https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=600&q=80',
        'description': 'Agricultural plant/aquatic science, livestock, soils, and crop management.',
        'subcategories': [
            {'value': 'agri_plant_science', 'label': 'Agricultural Plant Science'},
            {'value': 'agri_aquatic_science', 'label': 'Agricultural Aquatic Science'},
            {'value': 'animal_science', 'label': 'Animal Science'},
            {'value': 'feed_food_infrastructure', 'label': 'Feed/Food Infrastructure'},
            {'value': 'soils_crop_management', 'label': 'Soils & Crop Management'}
        ]
    },
    'bio_classification': {
        'value': 'bio_classification',
        'label': 'Bio-Classification',
        'image': 'https://images.unsplash.com/photo-1535083783855-76ae62b2914e?auto=format&fit=crop&w=600&q=80',
        'description': 'Biological taxonomies: vertebrates, invertebrates, plants, fungi, and microbes.',
        'subcategories': [
            {'value': 'animals_vertebrates', 'label': 'Animals/Vertebrates'},
            {'value': 'animals_invertebrates', 'label': 'Animals/Invertebrates'},
            {'value': 'bacteria_archaea', 'label': 'Bacteria/Archaea'},
            {'value': 'fungi', 'label': 'Fungi'},
            {'value': 'plants', 'label': 'Plants'},
            {'value': 'viruses_monera', 'label': 'Viruses/Monera'}
        ]
    },
    'biosphere': {
        'value': 'biosphere',
        'label': 'Biosphere',
        'image': 'https://images.unsplash.com/photo-1448375240586-882707db888b?auto=format&fit=crop&w=600&q=80',
        'description': 'Aquatic and terrestrial ecosystems, ecological dynamics, and vegetation.',
        'subcategories': [
            {'value': 'aquatic_ecosystems', 'label': 'Aquatic Ecosystems'},
            {'value': 'terrestrial_ecosystems', 'label': 'Terrestrial Ecosystems'},
            {'value': 'ecological_dynamics', 'label': 'Ecological Dynamics'},
            {'value': 'vegetation', 'label': 'Vegetation'},
            {'value': 'biogeochemical_cycles', 'label': 'Biogeochemical Cycles'}
        ]
    },
    'climate_indicators': {
        'value': 'climate_indicators',
        'label': 'Climate Indicators',
        'image': 'https://images.unsplash.com/photo-1561484930-998b6a7b22e8?auto=format&fit=crop&w=600&q=80',
        'description': 'Atmospheric, oceanic, cryospheric, and biospheric climate indicators.',
        'subcategories': [
            {'value': 'atmospheric_oceanic_indicators', 'label': 'Atmospheric/Oceanic Indicators'},
            {'value': 'cryospheric_indicators', 'label': 'Cryospheric Indicators'},
            {'value': 'biospheric_indicators', 'label': 'Biospheric Indicators'},
            {'value': 'paleoclimate_indicators', 'label': 'Paleoclimate Indicators'}
        ]
    },
    'cryosphere': {
        'value': 'cryosphere',
        'label': 'Cryosphere',
        'image': 'https://images.unsplash.com/photo-1517411032315-54ef2cb783bb?auto=format&fit=crop&w=600&q=80',
        'description': 'Glaciers, ice cores, sea ice, snow depth, permafrost, and icebergs.',
        'subcategories': [
            {'value': 'glaciers_ice_sheets', 'label': 'Glaciers/Ice Sheets'},
            {'value': 'ice_cores', 'label': 'Ice Cores'},
            {'value': 'sea_ice', 'label': 'Sea Ice'},
            {'value': 'snow_ice_depth_density', 'label': 'Snow/Ice Depth & Density'},
            {'value': 'frozen_ground_permafrost', 'label': 'Frozen Ground/Permafrost'},
            {'value': 'icebergs', 'label': 'Icebergs'}
        ]
    },
    'land_surface': {
        'value': 'land_surface',
        'label': 'Land Surface',
        'image': 'https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=600&q=80',
        'description': 'Topography, land use/cover, surface thermal properties, and soils.',
        'subcategories': [
            {'value': 'topography_elevation', 'label': 'Topography/Elevation'},
            {'value': 'land_use_land_cover', 'label': 'Land Use/Land Cover'},
            {'value': 'surface_thermal_properties', 'label': 'Surface Thermal Properties'},
            {'value': 'soils', 'label': 'Soils'},
            {'value': 'landscape_management', 'label': 'Landscape Management'}
        ]
    },
    'oceans': {
        'value': 'oceans',
        'label': 'Oceans',
        'image': 'https://images.unsplash.com/photo-1518837695005-2083093ee35b?auto=format&fit=crop&w=600&q=80',
        'description': 'Ocean currents, bathymetry, salinity, temperature, tides, and chemistry.',
        'subcategories': [
            {'value': 'bathymetry_seafloor', 'label': 'Bathymetry/Seafloor Topography'},
            {'value': 'ocean_circulation_currents', 'label': 'Ocean Circulation & Currents'},
            {'value': 'ocean_chemistry', 'label': 'Ocean Chemistry'},
            {'value': 'ocean_pressure', 'label': 'Ocean Pressure'},
            {'value': 'ocean_temperature', 'label': 'Ocean Temperature'},
            {'value': 'ocean_waves_tides', 'label': 'Ocean Waves & Tides'},
            {'value': 'sea_ice_extent', 'label': 'Sea Ice Extent'},
            {'value': 'salinity_density', 'label': 'Salinity/Density'}
        ]
    },
    'paleoclimate': {
        'value': 'paleoclimate',
        'label': 'Paleoclimate',
        'image': 'https://images.unsplash.com/photo-1509316975850-ff9c5deb0cd9?auto=format&fit=crop&w=600&q=80',
        'description': 'Historical climate proxy records: ice cores, tree rings, and sediment cores.',
        'subcategories': [
            {'value': 'ice_core_records', 'label': 'Ice Core Records'},
            {'value': 'ocean_lake_sediment_cores', 'label': 'Ocean/Lake Sediment Cores'},
            {'value': 'tree_ring_records', 'label': 'Tree Ring Records'},
            {'value': 'speleothems', 'label': 'Speleothems'},
            {'value': 'fossil_records', 'label': 'Fossil Records'}
        ]
    },
    'solid_earth': {
        'value': 'solid_earth',
        'label': 'Solid Earth',
        'image': 'https://images.unsplash.com/photo-1465146344425-f00d5f5c8f07?auto=format&fit=crop&w=600&q=80',
        'description': 'Tectonics, seismology, geomagnetism, volcanology, and geochemistry.',
        'subcategories': [
            {'value': 'tectonics_seismology', 'label': 'Tectonics/Seismology'},
            {'value': 'geomagnetism', 'label': 'Geomagnetism'},
            {'value': 'volcanology', 'label': 'Volcanology'},
            {'value': 'geochemistry', 'label': 'Geochemistry'},
            {'value': 'geomorphology', 'label': 'Geomorphology'}
        ]
    },
    'spectral_engineering': {
        'value': 'spectral_engineering',
        'label': 'Spectral/Engineering',
        'image': 'https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=600&q=80',
        'description': 'Remote sensing wavelengths, radar/lidar observations, and sensor calibration.',
        'subcategories': [
            {'value': 'radar_lidar_sensing', 'label': 'Radar/Lidar Sensing'},
            {'value': 'infrared_keys', 'label': 'Infrared Keys'},
            {'value': 'visible_wavelengths', 'label': 'Visible Wavelengths'},
            {'value': 'microwave_observations', 'label': 'Microwave Observations'},
            {'value': 'sensor_calibration', 'label': 'Sensor Calibration'}
        ]
    },
    'sun_earth_interaction': {
        'value': 'sun_earth_interaction',
        'label': 'Sun-earth Interaction',
        'image': 'https://images.unsplash.com/photo-1532635241-17e820acc59f?auto=format&fit=crop&w=600&q=80',
        'description': 'Solar energetic radiation, magnetosphere physics, flares, and particle flux.',
        'subcategories': [
            {'value': 'ionosphere_magnetosphere_physics', 'label': 'Ionosphere/Magnetosphere Physics'},
            {'value': 'solar_activity_flares', 'label': 'Solar Activity/Flares'},
            {'value': 'solar_energetic_particle_flux', 'label': 'Solar Energetic Particle Flux'},
            {'value': 'solar_energetic_radiation', 'label': 'Solar Energetic Radiation'}
        ]
    }
}

DATASET_CATEGORIES = [
    {'value': k, 'label': v['label'], 'description': v['description'], 'image': v['image']}
    for k, v in DATASET_CATEGORIES_MAP.items()
]


def save_upload(file, subfolder=''):
    original_name = secure_filename(file.filename)
    unique_name = f"{secrets.token_hex(8)}_{original_name}"
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
    return original_name, f"uploads/{unique_name}"


# //////////////////// public ////////////////////

@app.route('/')
def index():
    counts = {
        'expeditions': Expedition.query.filter_by(status='published').count(),
        'photos': Asset.query.filter_by(asset_type='photo').count(),
        'datasets': Asset.query.filter_by(asset_type='dataset').count(),
        'publications': Publication.query.filter_by(status='published').count(),
    }
    news_items = HomeFeed.query.filter_by(section='news', status='approved').order_by(HomeFeed.created_at.desc()).limit(6).all()
    did_you_know = HomeFeed.query.filter_by(section='did_you_know', status='approved').order_by(HomeFeed.created_at.desc()).limit(4).all()
    whats_new = HomeFeed.query.filter_by(section='whats_new', status='approved').order_by(HomeFeed.created_at.desc()).limit(4).all()
    latest = Expedition.query.filter_by(status='published').order_by(Expedition.id.desc()).limit(3).all()
    return render_template('home.html', counts=counts, latest=latest,
                            news_items=news_items, did_you_know=did_you_know, whats_new=whats_new)


@app.route('/archives')
def archives():
    region_counts = {r['value']: Expedition.query.filter_by(status='published', region=r['value']).count() for r in REGIONS}
    return render_template('archives.html', regions=REGIONS, region_counts=region_counts)


@app.route('/archives/<region>')
def archive_region(region):
    valid = {r['value'] for r in REGIONS}
    if region not in valid:
        abort(404)
    region_label = next(r['label'] for r in REGIONS if r['value'] == region)
    expeditions = Expedition.query.filter_by(status='published', region=region).order_by(Expedition.id.desc()).all()
    return render_template('archive_region.html', expeditions=expeditions, region=region, region_label=region_label)


@app.route('/expedition/<int:expedition_id>')
def expedition_detail(expedition_id):
    expedition = Expedition.query.get_or_404(expedition_id)
    if expedition.status != 'published' and not (current_user.is_authenticated and current_user.role == 'admin'):
        abort(404)
    drafts = ContentDraft.query.filter_by(expedition_id=expedition_id, status='approved').all()
    photo_assets = [a for a in expedition.assets if a.asset_type in ('photo', 'report_attachment') and a.file_path.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
    doc_assets = [a for a in expedition.assets if a not in photo_assets]
    return render_template('expedition_detail.html', expedition=expedition, drafts=drafts,
                            photo_assets=photo_assets, doc_assets=doc_assets)


@app.route('/datasets')
def datasets():
    query_str = request.args.get('q', '').strip()
    category_filter = request.args.get('category', '')
    region_filter = request.args.get('region', '')

    q = Asset.query.filter_by(asset_type='dataset')
    if category_filter:
        cat_keys = [category_filter]
        if category_filter == 'atmosphere':
            cat_keys.append('meteorological')
        elif category_filter == 'cryosphere':
            cat_keys.append('glaciology')
        elif category_filter == 'oceans':
            cat_keys.append('oceanography')
        q = q.filter(Asset.category.in_(cat_keys))

    if region_filter:
        q = q.filter(Asset.region == region_filter)

    if query_str:
        like = f"%{query_str}%"
        q = q.outerjoin(Expedition).filter(
            db.or_(
                Asset.title.ilike(like),
                Asset.original_filename.ilike(like),
                Asset.tags.ilike(like),
                Asset.category.ilike(like),
                Asset.subcategory.ilike(like),
                Asset.region.ilike(like),
                Expedition.title.ilike(like)
            )
        )

    assets = q.order_by(Asset.created_at.desc()).all()

    category_counts = {}
    for cat_key in DATASET_CATEGORIES_MAP.keys():
        cat_keys = [cat_key]
        if cat_key == 'atmosphere':
            cat_keys.append('meteorological')
        elif cat_key == 'cryosphere':
            cat_keys.append('glaciology')
        elif cat_key == 'oceans':
            cat_keys.append('oceanography')

        count_q = Asset.query.filter_by(asset_type='dataset').filter(Asset.category.in_(cat_keys))
        if region_filter:
            count_q = count_q.filter(Asset.region == region_filter)
        if query_str:
            like = f"%{query_str}%"
            count_q = count_q.outerjoin(Expedition).filter(
                db.or_(
                    Asset.title.ilike(like),
                    Asset.original_filename.ilike(like),
                    Asset.tags.ilike(like),
                    Asset.category.ilike(like),
                    Asset.subcategory.ilike(like),
                    Asset.region.ilike(like),
                    Expedition.title.ilike(like)
                )
            )
        category_counts[cat_key] = count_q.count()

    filtered_categories = DATASET_CATEGORIES
    if category_filter:
        filtered_categories = [c for c in DATASET_CATEGORIES if c['value'] == category_filter]
    elif region_filter or query_str:
        filtered_categories = [c for c in DATASET_CATEGORIES if category_counts.get(c['value'], 0) > 0]

    return render_template(
        'datasets.html',
        assets=assets,
        regions=REGIONS,
        categories=DATASET_CATEGORIES,
        filtered_categories=filtered_categories,
        category_map=DATASET_CATEGORIES_MAP,
        category_counts=category_counts,
        query=query_str,
        selected_category=category_filter,
        selected_region=region_filter
    )


@app.route('/datasets/category/<category_key>')
def dataset_category(category_key):
    if category_key not in DATASET_CATEGORIES_MAP:
        abort(404)
    category_info = DATASET_CATEGORIES_MAP[category_key]

    cat_keys = [category_key]
    if category_key == 'atmosphere':
        cat_keys.append('meteorological')
    elif category_key == 'cryosphere':
        cat_keys.append('glaciology')
    elif category_key == 'oceans':
        cat_keys.append('oceanography')

    subcat_counts = []
    for sub in category_info['subcategories']:
        count = Asset.query.filter_by(asset_type='dataset').filter(
            Asset.category.in_(cat_keys),
            db.or_(
                Asset.subcategory == sub['value'],
                Asset.tags.ilike(f"%{sub['value']}%")
            )
        ).count()
        subcat_counts.append({
            'value': sub['value'],
            'label': sub['label'],
            'count': count
        })

    return render_template(
        'dataset_category.html',
        category=category_info,
        subcategories=subcat_counts
    )


@app.route('/datasets/category/<category_key>/<subcategory_key>')
def dataset_subcategory(category_key, subcategory_key):
    if category_key not in DATASET_CATEGORIES_MAP:
        abort(404)
    category_info = DATASET_CATEGORIES_MAP[category_key]
    sub_info = next((s for s in category_info['subcategories'] if s['value'] == subcategory_key), None)
    if not sub_info:
        sub_info = {'value': subcategory_key, 'label': subcategory_key.replace('_', ' ').title()}

    cat_keys = [category_key]
    if category_key == 'atmosphere':
        cat_keys.append('meteorological')
    elif category_key == 'cryosphere':
        cat_keys.append('glaciology')
    elif category_key == 'oceans':
        cat_keys.append('oceanography')

    datasets_list = Asset.query.filter_by(asset_type='dataset').filter(
        Asset.category.in_(cat_keys),
        db.or_(
            Asset.subcategory == subcategory_key,
            Asset.tags.ilike(f"%{subcategory_key}%")
        )
    ).order_by(Asset.created_at.desc()).all()

    return render_template(
        'dataset_subcategory.html',
        category=category_info,
        subcategory=sub_info,
        datasets=datasets_list
    )


@app.route('/datasets/metadata/<int:asset_id>')
def dataset_metadata(asset_id):
    asset = Asset.query.get_or_404(asset_id)
    category_info = DATASET_CATEGORIES_MAP.get(asset.category, {
        'label': asset.category or 'General Science',
        'value': asset.category or 'general'
    })
    return render_template(
        'dataset_metadata.html',
        asset=asset,
        category_info=category_info
    )


@app.route('/asset/<int:asset_id>/preview')
def preview_asset(asset_id):
    asset = Asset.query.get_or_404(asset_id)
    rel_filename = asset.file_path.split('/', 1)[-1] if '/' in asset.file_path else asset.file_path
    full_path = os.path.join(app.config['UPLOAD_FOLDER'], rel_filename)

    if filename_ext := rel_filename.lower():
        if filename_ext.endswith(('.csv', '.xlsx', '.xls')):
            import pandas as pd
            try:
                if filename_ext.endswith('.csv'):
                    df = pd.read_csv(full_path, nrows=20)
                else:
                    df = pd.read_excel(full_path, nrows=20)
                
                columns = [str(c) for c in df.columns]
                rows = df.fillna('').values.tolist()
                return {
                    'success': True,
                    'type': 'tabular',
                    'title': asset.title or asset.original_filename,
                    'columns': columns,
                    'rows': rows,
                    'total_preview_rows': len(rows)
                }
            except Exception as e:
                return {'success': False, 'error': f'Could not parse tabular dataset: {str(e)}'}

    return {
        'success': True,
        'type': 'media',
        'title': asset.title or asset.original_filename,
        'url': url_for('uploaded_file', filename=rel_filename),
        'asset_type': asset.asset_type
    }


@app.route('/asset/<int:asset_id>/explain', methods=['GET', 'POST'])
def explain_asset(asset_id):
    asset = Asset.query.get_or_404(asset_id)
    if not asset.plain_explanation or request.args.get('force') == '1':
        rel_filename = asset.file_path.split('/', 1)[-1] if '/' in asset.file_path else asset.file_path
        full_path = os.path.join(app.config['UPLOAD_FOLDER'], rel_filename)
        desc = describe_dataset(full_path) if os.path.exists(full_path) else (asset.title or asset.original_filename)
        explanation = generate_plain_explanation(title=asset.title or asset.original_filename, description=desc or asset.title, source_type="dataset")
        asset.plain_explanation = explanation or f"This dataset, '{asset.title}', contains scientific observations collected in the {asset.region or 'polar'} region."
        db.session.commit()
    return {'success': True, 'title': asset.title or asset.original_filename, 'explanation': asset.plain_explanation}


@app.route('/photos')
def photos():
    query_str = request.args.get('q', '').strip()
    category_filter = request.args.get('category', '')
    region_filter = request.args.get('region', '')
    
    q = Asset.query.filter_by(asset_type='photo')
    if category_filter:
        q = q.filter(Asset.category == category_filter)
    if region_filter:
        q = q.filter(Asset.region == region_filter)
    if query_str:
        like = f"%{query_str}%"
        q = q.filter(db.or_(Asset.title.ilike(like), Asset.tags.ilike(like), Asset.original_filename.ilike(like)))
    assets = q.order_by(Asset.created_at.desc()).all()
    return render_template(
        'photos.html',
        assets=assets,
        categories=PHOTO_VIDEO_CATEGORIES,
        regions=REGIONS,
        query=query_str,
        selected_category=category_filter,
        selected_region=region_filter
    )


@app.route('/videos')
def videos():
    query_str = request.args.get('q', '').strip()
    category_filter = request.args.get('category', '')
    region_filter = request.args.get('region', '')
    
    q = Asset.query.filter_by(asset_type='video')
    if category_filter:
        q = q.filter(Asset.category == category_filter)
    if region_filter:
        q = q.filter(Asset.region == region_filter)
    if query_str:
        like = f"%{query_str}%"
        q = q.filter(db.or_(Asset.title.ilike(like), Asset.tags.ilike(like), Asset.original_filename.ilike(like)))
    assets = q.order_by(Asset.created_at.desc()).all()
    return render_template(
        'videos.html',
        assets=assets,
        categories=PHOTO_VIDEO_CATEGORIES,
        regions=REGIONS,
        query=query_str,
        selected_category=category_filter,
        selected_region=region_filter
    )


@app.route('/publications')
def publications():
    query_str = request.args.get('q', '').strip()
    pub_type = request.args.get('type', '')
    region_filter = request.args.get('region', '')

    q = Publication.query.filter(Publication.status == 'published')
    if query_str:
        like = f"%{query_str}%"
        q = q.filter(db.or_(Publication.title.ilike(like), Publication.authors.ilike(like), Publication.abstract.ilike(like)))
    if pub_type:
        q = q.filter(Publication.pub_type == pub_type)
    if region_filter:
        q = q.filter(Publication.region == region_filter)

    results = q.order_by(Publication.year.desc()).all()
    pub_types = [
        {'value': 'journal', 'label': 'Journal Articles'},
        {'value': 'technical_report', 'label': 'Technical Reports'},
        {'value': 'conference', 'label': 'Conference Proceedings'},
        {'value': 'thesis', 'label': 'Theses'},
        {'value': 'book', 'label': 'Books'},
    ]
    return render_template('publications.html', publications=results, pub_types=pub_types, regions=REGIONS,
                            query=query_str, selected_type=pub_type, selected_region=region_filter)


@app.route('/institutional-activities')
def institutional_activities():
    query_str = request.args.get('q', '').strip()
    type_filter = request.args.get('type', '')
    q = InstitutionalActivity.query.filter_by(status='published')
    if type_filter:
        q = q.filter_by(activity_type=type_filter)
    if query_str:
        like = f"%{query_str}%"
        q = q.filter(db.or_(
            InstitutionalActivity.title.ilike(like),
            InstitutionalActivity.summary.ilike(like),
            InstitutionalActivity.venue.ilike(like),
            InstitutionalActivity.organiser.ilike(like)
        ))
    activities = q.order_by(InstitutionalActivity.date.desc()).all()
    return render_template('institutional_activities.html', activities=activities,
                            activity_types=ACTIVITY_TYPES, query=query_str, selected_type=type_filter)


@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    as_attachment = request.args.get('download') == '1'
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=as_attachment)


@app.route('/asset/<int:asset_id>/preview')
def asset_preview(asset_id):
    asset = Asset.query.get_or_404(asset_id)
    filename = asset.file_path.split('/', 1)[-1] if asset.file_path else ''
    full_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    url = url_for('uploaded_file', filename=filename)

    if filename.lower().endswith(('.csv', '.xlsx', '.xls')):
        try:
            if filename.lower().endswith('.csv'):
                df = pd.read_csv(full_path, nrows=20)
            else:
                df = pd.read_excel(full_path, nrows=20)
            df = df.fillna('')
            cols = [str(c) for c in df.columns]
            rows = [[str(v) for v in row] for row in df.values.tolist()]
            return jsonify({
                'success': True,
                'title': asset.title or asset.original_filename,
                'type': 'tabular',
                'columns': cols,
                'rows': rows,
                'total_preview_rows': len(rows),
                'url': url
            })
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})

    elif filename.lower().endswith('.pdf') or asset.asset_type in ['document', 'report', 'pdf']:
        return jsonify({
            'success': True,
            'title': asset.title or asset.original_filename,
            'type': 'pdf',
            'asset_type': 'pdf',
            'url': url
        })

    elif asset.asset_type in ['photo', 'video'] or filename.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.mp4', '.mov')):
        return jsonify({
            'success': True,
            'title': asset.title or asset.original_filename,
            'type': asset.asset_type,
            'asset_type': asset.asset_type,
            'url': url
        })

    return jsonify({
        'success': True,
        'title': asset.title or asset.original_filename,
        'type': 'pdf' if filename.lower().endswith('.pdf') else 'unknown',
        'url': url
    })


# //////////////////// auth ////////////////////

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = Admin.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash("invalid credentials")
    return render_template('login.html', form=form)


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


@app.route("/logout", methods=['GET', 'POST'])
def logout():
    logout_user()
    return redirect(url_for('index'))


# //////////////////// dashboard / review ////////////////////

@app.route("/dashboard")
@admin_required
def dashboard():
    stats = {
        'total_expeditions': Expedition.query.count(),
        'published_expeditions': Expedition.query.filter_by(status='published').count(),
        'pending_expeditions': Expedition.query.filter_by(status='pending').count(),
        'photos': Asset.query.filter_by(asset_type='photo').count(),
        'videos': Asset.query.filter_by(asset_type='video').count(),
        'datasets': Asset.query.filter_by(asset_type='dataset').count(),
        'publications': Publication.query.count(),
        'total_assets': Asset.query.count(),
        'draft_content': ContentDraft.query.filter_by(status='draft').count(),
        'approved_content': ContentDraft.query.filter_by(status='approved').count(),
    }
    return render_template('dashboard.html', stats=stats)


@app.route('/review')
@admin_required
def review():
    draft_content = ContentDraft.query.filter_by(status='draft').all()
    home_feed_drafts = HomeFeed.query.filter_by(status='draft').all()
    return render_template('review.html', draft_content=draft_content, home_feed_drafts=home_feed_drafts)


# ---- publish/approve (unchanged behavior) ----

@app.route('/expedition/<int:expedition_id>/publish', methods=['POST'])
@admin_required
def publish_expedition(expedition_id):
    Expedition.query.get_or_404(expedition_id).status = 'published'
    db.session.commit()
    flash('Expedition published.', 'success')
    return redirect(url_for('review'))


@app.route('/publications/<int:pub_id>/publish', methods=['POST'])
@admin_required
def publish_publication(pub_id):
    Publication.query.get_or_404(pub_id).status = 'published'
    db.session.commit()
    flash('Publication published.', 'success')
    return redirect(url_for('review'))


@app.route('/activities/<int:activity_id>/publish', methods=['POST'])
@admin_required
def publish_activity(activity_id):
    InstitutionalActivity.query.get_or_404(activity_id).status = 'published'
    db.session.commit()
    flash('Activity published.', 'success')
    return redirect(url_for('review'))


@app.route('/content/<int:draft_id>/approve', methods=['POST'])
@admin_required
def approve_content(draft_id):
    ContentDraft.query.get_or_404(draft_id).status = 'approved'
    db.session.commit()
    flash('Content approved.', 'success')
    return redirect(url_for('review'))


@app.route('/homefeed/<int:item_id>/approve', methods=['POST'])
@admin_required
def approve_home_feed(item_id):
    HomeFeed.query.get_or_404(item_id).status = 'approved'
    db.session.commit()
    flash('Homepage item approved.', 'success')
    return redirect(url_for('review'))


@app.route('/content/<int:draft_id>/delete', methods=['POST'])
@admin_required
def delete_content(draft_id):
    draft = ContentDraft.query.get_or_404(draft_id)
    db.session.delete(draft)
    db.session.commit()
    flash('Content draft deleted.', 'success')
    return redirect(url_for('review'))


@app.route('/homefeed/<int:item_id>/delete', methods=['POST'])
@admin_required
def delete_home_feed(item_id):
    item = HomeFeed.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash('Homepage item deleted.', 'success')
    return redirect(url_for('review'))

# ---- delete published/live content (admin-only "delete whatever" controls) ----

def _delete_file_if_local(rel_path):
    """Best-effort removal of an uploaded file from disk. rel_path looks like
    'uploads/<name>'. Never raises — a missing/already-gone file is fine."""
    if not rel_path:
        return
    try:
        full_path = os.path.join(app.config['UPLOAD_FOLDER'], rel_path.split('/', 1)[-1])
        if os.path.isfile(full_path):
            os.remove(full_path)
    except Exception:
        pass


@app.route('/expedition/<int:expedition_id>/delete', methods=['POST'])
@admin_required
def delete_expedition(expedition_id):
    expedition = Expedition.query.get_or_404(expedition_id)
    for asset in expedition.assets:
        _delete_file_if_local(asset.file_path)
    db.session.delete(expedition)  # cascades to assets, content_drafts, home_feed_items
    db.session.commit()
    flash('Expedition and all its attached files deleted.', 'success')
    return redirect(request.referrer or url_for('dashboard'))


@app.route('/publications/<int:pub_id>/delete', methods=['POST'])
@admin_required
def delete_publication(pub_id):
    pub = Publication.query.get_or_404(pub_id)
    _delete_file_if_local(pub.file_path)
    db.session.delete(pub)
    db.session.commit()
    flash('Publication deleted.', 'success')
    return redirect(request.referrer or url_for('publications'))


@app.route('/activities/<int:activity_id>/delete', methods=['POST'])
@admin_required
def delete_activity(activity_id):
    activity = InstitutionalActivity.query.get_or_404(activity_id)
    _delete_file_if_local(activity.file_path)
    for img in activity.images:
        _delete_file_if_local(img.image_path)
    _delete_file_if_local(activity.image_path)  # legacy single-image field, if present
    db.session.delete(activity)  # cascades to institutional_activity_image rows
    db.session.commit()
    flash('Activity deleted.', 'success')
    return redirect(request.referrer or url_for('institutional_activities'))


@app.route('/asset/<int:asset_id>/delete', methods=['POST'])
@admin_required
def delete_asset(asset_id):
    """Covers photos, videos, and datasets — anything stored as an Asset row."""
    asset = Asset.query.get_or_404(asset_id)
    _delete_file_if_local(asset.file_path)
    asset_type = asset.asset_type
    db.session.delete(asset)
    db.session.commit()
    flash(f'{asset_type.capitalize()} deleted.', 'success')
    return redirect(request.referrer or url_for('dashboard'))
# ---- EDIT routes — the missing piece from point 7 ----

@app.route('/expedition/<int:expedition_id>/edit', methods=['POST'])
@admin_required
def edit_expedition(expedition_id):
    e = Expedition.query.get_or_404(expedition_id)
    e.title = request.form.get('title', e.title).strip()
    e.summary = request.form.get('summary', e.summary)
    db.session.commit()
    flash('Expedition updated.', 'success')
    return redirect(url_for('review'))


@app.route('/content/<int:draft_id>/edit', methods=['POST'])
@admin_required
def edit_content(draft_id):
    d = ContentDraft.query.get_or_404(draft_id)
    d.text = request.form.get('text', d.text)
    db.session.commit()
    flash('Content draft updated.', 'success')
    return redirect(url_for('review'))


@app.route('/homefeed/<int:item_id>/edit', methods=['POST'])
@admin_required
def edit_home_feed(item_id):
    item = HomeFeed.query.get_or_404(item_id)
    item.title = request.form.get('title', item.title).strip()
    item.text = request.form.get('text', item.text)
    db.session.commit()
    flash('Homepage item updated.', 'success')
    return redirect(url_for('review'))


# //////////////////// UPLOAD — separate flow per content type ////////////////////

@app.route('/upload/report', methods=['GET', 'POST'])
@login_required
def upload_report():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        expedition_number = request.form.get('expedition_number', '').strip()
        season = request.form.get('season', '').strip()
        lead_pi = request.form.get('lead_pi', '').strip()
        location_name = request.form.get('location_name', '').strip()
        region = request.form.get('region', '')
        latitude = request.form.get('latitude', '').strip()
        longitude = request.form.get('longitude', '').strip()
        files = request.files.getlist('files')  # main report PDF(s) + optional embedded images

        if not title:
            flash('Title is required.', 'danger')
            return redirect(url_for('upload_report'))

        expedition = Expedition(
            title=title, expedition_number=expedition_number or None, season=season or None,
            lead_pi=lead_pi or None, location_name=location_name or None, region=region or None,
            latitude=latitude or None, longitude=longitude or None, status='published',
        )
        db.session.add(expedition)
        db.session.flush()

        saved_count, skipped, extracted_text = 0, [], ""
        for file in files:
            if not file or file.filename == '':
                continue
            is_pdf = file.filename.lower().endswith(('.pdf', '.docx'))
            asset_type = 'report' if is_pdf else 'report_attachment'
            if not allowed_file(file.filename, asset_type):
                skipped.append(file.filename)
                continue
            original_name, rel_path = save_upload(file)
            db.session.add(Asset(expedition_id=expedition.id, file_path=rel_path,
                                  original_filename=original_name, asset_type=asset_type))
            saved_count += 1
            if is_pdf and not extracted_text:
                extracted_text = extract_text_from_pdf(os.path.join(app.config['UPLOAD_FOLDER'], rel_path.split('/', 1)[-1]))

        expedition.description = extracted_text or title

        if extracted_text:
            try:
                result = generate_content(title=title, description=extracted_text, category='expedition report')
                expedition.summary = result.get('website_blurb')
                db.session.add(ContentDraft(expedition_id=expedition.id, platform='website', text=result.get('website_blurb', ''), status='draft'))
                db.session.add(ContentDraft(expedition_id=expedition.id, platform='social_caption_1', text=result.get('social_caption_1', ''), status='draft'))
                db.session.add(ContentDraft(expedition_id=expedition.id, platform='social_caption_2', text=result.get('social_caption_2', ''), status='draft'))
            except Exception as e:
                flash(f'Report saved, but outreach content generation failed: {e}', 'danger')

            try:
                feed_items = generate_home_feed_items(title=title, description=extracted_text, context_label=f"{region or 'polar'} expedition report")
                dyk = feed_items.get('did_you_know', {})
                news = feed_items.get('newsflash', {})
                db.session.add(HomeFeed(section='did_you_know', title=dyk.get('headline', f"Did You Know? {title}"),
                                         text=dyk.get('text', ''), source_type='report',
                                         expedition_id=expedition.id, status='draft'))
                db.session.add(HomeFeed(section='news', title=news.get('headline', f"Newsflash: {title}"),
                                         text=news.get('text', result.get('website_blurb', '')), source_type='report',
                                         expedition_id=expedition.id, status='draft'))
            except Exception as e:
                flash(f'Report saved, but homepage feed generation failed: {e}', 'danger')
        else:
            flash('No readable PDF found — outreach content was not generated.', 'danger')

        db.session.commit()
        if skipped:
            flash(f"Skipped invalid files: {', '.join(skipped)}", 'danger')
        flash(f'Report uploaded and published with {saved_count} file(s). Generated outreach content and homepage feed items submitted to Review Queue.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('upload_report.html', regions=REGIONS)


@app.route('/upload/dataset', methods=['GET', 'POST'])
@login_required
def upload_dataset():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '')
        subcategory = request.form.get('subcategory', '')
        region = request.form.get('region', '')
        expedition_id = request.form.get('expedition_id', type=int)
        file = request.files.get('file')

        if not title or not file or file.filename == '':
            flash('Title and a dataset file are required.', 'danger')
            return redirect(url_for('upload_dataset'))

        if not allowed_file(file.filename, 'dataset'):
            flash('Invalid dataset file type. Use CSV, XLSX, XLS, or JSON.', 'danger')
            return redirect(url_for('upload_dataset'))

        original_name, rel_path = save_upload(file)
        full_path = os.path.join(app.config['UPLOAD_FOLDER'], rel_path.split('/', 1)[-1])

        asset = Asset(
            expedition_id=expedition_id or None,
            file_path=rel_path,
            original_filename=original_name,
            asset_type='dataset',
            title=title,
            category=category or None,
            subcategory=subcategory or None,
            region=region or None
        )
        db.session.add(asset)
        db.session.flush()

        description = describe_dataset(full_path)
        try:
            if description:
                asset.plain_explanation = generate_plain_explanation(title=title, description=description, source_type="dataset")

                feed_items = generate_home_feed_items(title=title, description=description,
                                                     context_label="a raw scientific dataset — translate the numbers into a plain-language insight")
                dyk = feed_items.get('did_you_know', {})
                news = feed_items.get('newsflash', {})
                db.session.add(HomeFeed(section='did_you_know', title=dyk.get('headline', f"Did You Know? {title}"),
                                         text=dyk.get('text', ''), source_type='dataset',
                                         asset_id=asset.id, status='draft'))
                db.session.add(HomeFeed(section='news', title=news.get('headline', f"Newsflash: {title}"),
                                         text=news.get('text', ''), source_type='dataset',
                                         asset_id=asset.id, status='draft'))
            else:
                flash('File saved, but its contents could not be parsed for a homepage summary.', 'danger')
        except Exception as e:
            flash(f'File saved, but homepage feed generation failed: {e}', 'danger')

        db.session.commit()
        flash('Dataset uploaded and published. Homepage feed items submitted to Review Queue.', 'success')
        return redirect(url_for('dashboard'))

    expeditions = Expedition.query.order_by(Expedition.title).all()
    return render_template(
        'upload_dataset.html',
        regions=REGIONS,
        categories=DATASET_CATEGORIES,
        category_map=DATASET_CATEGORIES_MAP,
        expeditions=expeditions
    )


@app.route('/upload/photo', methods=['GET', 'POST'])
@login_required
def upload_photo():
    if request.method == 'POST':
        category = request.form.get('category', '')
        tags = request.form.get('tags', '').strip()
        expedition_id = request.form.get('expedition_id', type=int)
        files = request.files.getlist('files')

        if not category or not files:
            flash('Category and at least one photo are required.', 'danger')
            return redirect(url_for('upload_photo'))

        saved_count, skipped = 0, []
        for file in files:
            if not file or file.filename == '':
                continue
            if not allowed_file(file.filename, 'photo'):
                skipped.append(file.filename)
                continue
            original_name, rel_path = save_upload(file)
            db.session.add(Asset(expedition_id=expedition_id or None, file_path=rel_path,
                                  original_filename=original_name, asset_type='photo',
                                  title=original_name.rsplit('.', 1)[0], category=category, tags=tags or None))
            saved_count += 1
        db.session.commit()
        if skipped:
            flash(f"Skipped invalid files: {', '.join(skipped)}", 'danger')
        flash(f'{saved_count} photo(s) uploaded.', 'success')
        return redirect(url_for('dashboard'))

    expeditions = Expedition.query.order_by(Expedition.title).all()
    return render_template('upload_photo.html', categories=PHOTO_VIDEO_CATEGORIES, expeditions=expeditions)


@app.route('/upload/video', methods=['GET', 'POST'])
@login_required
def upload_video():
    if request.method == 'POST':
        category = request.form.get('category', '')
        expedition_id = request.form.get('expedition_id', type=int)
        files = request.files.getlist('files')

        if not category or not files:
            flash('Category and at least one video are required.', 'danger')
            return redirect(url_for('upload_video'))

        saved_count, skipped = 0, []
        for file in files:
            if not file or file.filename == '':
                continue
            if not allowed_file(file.filename, 'video'):
                skipped.append(file.filename)
                continue
            original_name, rel_path = save_upload(file)
            db.session.add(Asset(expedition_id=expedition_id or None, file_path=rel_path,
                                  original_filename=original_name, asset_type='video',
                                  title=original_name.rsplit('.', 1)[0], category=category))
            saved_count += 1
        db.session.commit()
        if skipped:
            flash(f"Skipped invalid files: {', '.join(skipped)}", 'danger')
        flash(f'{saved_count} video(s) uploaded.', 'success')
        return redirect(url_for('dashboard'))

    expeditions = Expedition.query.order_by(Expedition.title).all()
    return render_template('upload_video.html', categories=PHOTO_VIDEO_CATEGORIES, expeditions=expeditions)


@app.route('/upload/publication', methods=['GET', 'POST'])
@login_required
def new_publication():
    if request.method == 'POST':
        pub = Publication(
            title=request.form.get('title', '').strip(), authors=request.form.get('authors', '').strip(),
            year=request.form.get('year', type=int), pub_type=request.form.get('pub_type', ''),
            abstract=request.form.get('abstract', '').strip(), doi=request.form.get('doi', '').strip(),
            source_url=request.form.get('source_url', '').strip(), region=request.form.get('region', ''),
            discipline=request.form.get('discipline', '').strip(), status='published',
        )
        file = request.files.get('file')
        if file and file.filename:
            original_name, rel_path = save_upload(file)
            pub.file_path = rel_path
        db.session.add(pub)
        db.session.flush()

        if pub.abstract or pub.title:
            db.session.add(HomeFeed(
                section='news',
                title=pub.title,
                text=pub.abstract or pub.title,
                source_type='publication',
                status='approved'
            ))

        db.session.commit()
        flash('Publication published.', 'success')
        return redirect(url_for('publications'))
    return render_template('new_publication.html', regions=REGIONS)


@app.route('/upload/activity', methods=['GET', 'POST'])
@login_required
def upload_activity():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        activity_type = request.form.get('activity_type', '')
        date_str = request.form.get('date', '')
        venue = request.form.get('venue', '').strip()
        organiser = request.form.get('organiser', '').strip()
        summary = request.form.get('summary', '').strip()

        if not title or not activity_type:
            flash('Title and activity type are required.', 'danger')
            return redirect(url_for('upload_activity'))

        activity = InstitutionalActivity(
            title=title, activity_type=activity_type,
            date=datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else None,
            venue=venue or None, organiser=organiser or None, summary=summary or None, status='published',
        )

        doc_file = request.files.get('file')
        if doc_file and doc_file.filename:
            _, rel_path = save_upload(doc_file)
            activity.file_path = rel_path

        db.session.add(activity)
        db.session.flush()

        image_files = request.files.getlist('images')
        for image_file in image_files:
            if not image_file or image_file.filename == '':
                continue
            if not allowed_file(image_file.filename, 'photo'):
                continue
            _, rel_path = save_upload(image_file)
            db.session.add(InstitutionalActivityImage(activity_id=activity.id, image_path=rel_path))

        if activity.summary or activity.title:
            db.session.add(HomeFeed(
                section='news',
                title=activity.title,
                text=activity.summary or activity.title,
                source_type='activity',
                status='approved'
            ))

        db.session.commit()
        flash('Activity published.', 'success')
        return redirect(url_for('institutional_activities'))

    return render_template('upload_activity.html', activity_types=ACTIVITY_TYPES)


@app.route('/expedition/<int:expedition_id>/generate', methods=['POST'])
@login_required
def generate(expedition_id):
    expedition = Expedition.query.get_or_404(expedition_id)
    result = generate_content(title=expedition.title, description=expedition.description or '', category='expedition record')
    expedition.summary = result.get('website_blurb')

    ContentDraft.query.filter_by(expedition_id=expedition.id).delete()

    db.session.add(ContentDraft(expedition_id=expedition.id, platform='website', text=result.get('website_blurb', ''), status='draft'))
    db.session.add(ContentDraft(expedition_id=expedition.id, platform='social_caption_1', text=result.get('social_caption_1', ''), status='draft'))
    db.session.add(ContentDraft(expedition_id=expedition.id, platform='social_caption_2', text=result.get('social_caption_2', ''), status='draft'))

    feed_items = generate_home_feed_items(title=expedition.title, description=expedition.description or '', context_label="Expedition Report")
    dyk = feed_items.get('did_you_know', {})
    news = feed_items.get('newsflash', {})

    db.session.add(HomeFeed(
        section='did_you_know',
        title=dyk.get('headline', f"Did You Know? {expedition.title}"),
        text=dyk.get('text', ''),
        source_type='report',
        expedition_id=expedition.id,
        status='draft'
    ))
    db.session.add(HomeFeed(
        section='news',
        title=news.get('headline', f"Newsflash: {expedition.title}"),
        text=news.get('text', result.get('website_blurb', '')),
        source_type='report',
        expedition_id=expedition.id,
        status='draft'
    ))

    db.session.commit()
    flash('Outreach content generated (1 Website Post + 2 Social Captions). Submitted to Review Queue.', 'success')
    return redirect(url_for('expedition_detail', expedition_id=expedition.id))
