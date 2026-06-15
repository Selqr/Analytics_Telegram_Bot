import axios from 'axios';

// Get API key and other params from URL/Telegram
export const getParams = () => {
  const hashParams = new URLSearchParams(window.location.hash.substring(1));
  const urlParams = new URLSearchParams(window.location.search);
  
  return {
    apiKey: hashParams.get('api_key') || urlParams.get('api_key') || localStorage.getItem('api_key') || '',
    projectId: hashParams.get('project_id') || urlParams.get('project_id') || null,
  };
};

const { apiKey } = getParams();
if (apiKey) localStorage.setItem('api_key', apiKey);

const api = axios.create({
  baseURL: '/api/v1/metrics',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add a request interceptor to always use the latest API key
api.interceptors.request.use((config) => {
  const { apiKey } = getParams();
  if (apiKey) {
    config.headers['X-API-Key'] = apiKey;
  }
  return config;
});

export const metricsApi = {
  getProjects: async () => {
    const { apiKey } = getParams();
    const response = await axios.get('/api/v1/db/projects', {
      headers: { 
        'X-API-Key': apiKey,
        'Content-Type': 'application/json'
      }
    });
    return response.data || [];
  },

  getDashboard: async (redmineProjectId = null, period = 'month') => {
    const response = await api.get('/dashboard', {
      params: { redmine_project_id: redmineProjectId, period }
    });
    return response.data;
  },

  getProjectsHours: async (period = 'month', redmineProjectId = null) => {
    const { apiKey } = getParams();
    const response = await axios.get('/api/v1/db/projects/hours', {
      headers: { 
        'X-API-Key': apiKey,
        'Content-Type': 'application/json'
      },
      params: { period, redmine_project_id: redmineProjectId }
    });
    return response.data;
  },

  getToReviewStats: async (redmineProjectId = null) => {
    const { apiKey } = getParams();
    const response = await axios.get('/api/v1/db/projects/to-review', {
      headers: { 
        'X-API-Key': apiKey,
        'Content-Type': 'application/json'
      },
      params: { redmine_project_id: redmineProjectId }
    });
    // Map backend's total_tasks to frontend's expected total_to_review
    const data = response.data;
    return {
      ...data,
      total_to_review: data.total_tasks
    };
  },

  getTimeByUser: async (redmineProjectId = null, period = 'month') => {
    const response = await api.get('/dashboard', {
      params: { redmine_project_id: redmineProjectId, period }
    });
    // Get user_detailed from time_tracking_stats
    return response.data?.time_tracking_stats;
  },

  getProjectHoursComparison: async (period = 'month', redmineProjectId = null) => {
    const { apiKey } = getParams();
    const response = await axios.get('/api/v1/db/projects/hours', {
      headers: { 
        'X-API-Key': apiKey,
        'Content-Type': 'application/json'
      },
      params: { period, redmine_project_id: redmineProjectId }
    });
    // Transform backend's project hours data to frontend's expected format
    const projectsData = response.data?.projects || [];
    const totalExpected = projectsData.reduce((sum, p) => sum + (p.expected_hours || 0), 0);
    const totalActual = projectsData.reduce((sum, p) => sum + (p.spent_hours || 0), 0);
    const overallStatus = totalActual > totalExpected * 1.1 ? 'over' : 
                          totalActual < totalExpected * 0.8 ? 'warning' : 'on_track';
    return {
      total_expected: totalExpected,
      total_actual: totalActual,
      overall_status: overallStatus,
      projects: projectsData.map(p => ({
        id: p.redmine_id,
        name: p.project_name,
        expected_hours: p.expected_hours || 0,
        actual_hours: p.spent_hours || 0,
        percent_complete: p.completion_percent || 0,
        status: (p.completion_percent || 0) > 100 ? 'over' :
                (p.completion_percent || 0) < 80 ? 'warning' : 'on_track'
      }))
    };
  }
};
