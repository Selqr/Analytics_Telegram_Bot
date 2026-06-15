import React, { useState, useEffect } from 'react';
import {
  Activity, Clock, BarChart3, AlertCircle, RefreshCw,
  LayoutDashboard, Filter, CheckCircle2, Users, Target, FileText
} from 'lucide-react';
import { MetricCard } from './components/MetricCard';
import { HealthGauge } from './components/HealthGauge';
import { metricsApi } from './api';
import { getParams } from './api';
import {
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, Legend, PieChart, Pie, Cell
} from 'recharts';
import { motion } from 'framer-motion';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#14b8a6', '#f43f5e'];

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.5 } }
};

const staggerContainer = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1 }
  }
};

function App() {
  const [loading, setLoading] = useState(true);
  const [projects, setProjects] = useState([]);
  const [selectedProject, setSelectedProject] = useState(null);
  const [period, setPeriod] = useState('month');
  const [customStart, setCustomStart] = useState('');
  const [customEnd, setCustomEnd] = useState('');

  const [data, setData] = useState(null);
  const [hoursData, setHoursData] = useState(null);
  const [toReviewData, setToReviewData] = useState(null);
  const [error, setError] = useState(null);

  const getEffectivePeriod = (p) => {
    if (p === 'custom' && customStart && customEnd) {
      return `${customStart}|${customEnd}`;
    }
    return p === 'custom' ? 'month' : p;
  };

  useEffect(() => {
    loadInitialData();
    if (window.Telegram?.WebApp) {
      window.Telegram.WebApp.ready();
      window.Telegram.WebApp.expand();
    }
  }, []);

  const loadInitialData = async () => {
    try {
      const { projectId } = getParams();
      const initialProjectId = projectId ? Number(projectId) : null;
      setSelectedProject(initialProjectId);
      
      const [projectsList, dashboardData, hoursStats, toReviewStats] = await Promise.all([
        metricsApi.getProjects(),
        metricsApi.getDashboard(initialProjectId, getEffectivePeriod(period)),
        metricsApi.getProjectsHours(getEffectivePeriod(period), initialProjectId),
        metricsApi.getToReviewStats(initialProjectId)
      ]);
      setProjects(projectsList);
      setData(dashboardData);
      setHoursData(hoursStats);
      setToReviewData(toReviewStats);
    } catch (err) {
      console.error('Failed to load initial data:', err);
      setError('Ошибка при загрузке данных');
    } finally {
      setLoading(false);
    }
  };

  const fetchAllData = async (redmineProjectId, currentPeriod) => {
    setLoading(true);
    setError(null);
    try {
      const effectivePeriod = getEffectivePeriod(currentPeriod || period);
      const [dashboardData, hoursStats, toReviewStats] = await Promise.all([
        metricsApi.getDashboard(redmineProjectId, effectivePeriod),
        metricsApi.getProjectsHours(effectivePeriod, redmineProjectId),
        metricsApi.getToReviewStats(redmineProjectId)
      ]);
      setData(dashboardData);
      setHoursData(hoursStats);
      setToReviewData(toReviewStats);
    } catch (err) {
      console.error('Failed to fetch data:', err);
      setError(err.response?.data?.detail || err.message || 'Ошибка загрузки данных');
    } finally {
      setLoading(false);
    }
  };

  const handleProjectChange = (id) => {
    const redmineProjectId = id === "" ? null : Number(id);
    setSelectedProject(redmineProjectId);
    fetchAllData(redmineProjectId);
  };

  const handlePeriodChange = (p) => {
    setPeriod(p);
    if (p !== 'custom') {
      fetchAllData(selectedProject, p);
    }
  };

  const handleCustomDateApply = () => {
    if (customStart && customEnd) {
      fetchAllData(selectedProject, 'custom');
    }
  };

  if (loading && !data) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-950">
        <div className="flex flex-col items-center gap-4">
          <RefreshCw className="w-8 h-8 text-primary animate-spin" />
          <p className="text-slate-400">Загрузка аналитики...</p>
        </div>
      </div>
    );
  }

  const workloadData = data?.workload_distribution?.workload || [];
  const timeTracking = data?.time_tracking_stats || {};
  const deadlines = data?.deadlines || {};
  // Backend returns workload metrics at top level, not inside 'workload' object
  const backlog = data?.backlog || {};
  const backlogChange = data?.backlog_change || {};
  const inflowRatio = data?.inflow_ratio || {};
  const velocity = data?.velocity || {};
  const oldTasks = data?.old_tasks || {};

  const hoursChartData = hoursData?.projects?.map(p => ({
    name: p.project_name.substring(0, 15),
    'Требуемые часы': p.expected_hours || 0,
    'Затраченные часы': p.spent_hours || 0
  })) || [];

  return (
    <div className="min-h-screen p-4 md:p-8 max-w-[1400px] mx-auto bg-slate-950 text-slate-200 overflow-x-hidden">
      {/* Header */}
      <header className="flex flex-col xl:flex-row justify-between items-start xl:items-center gap-4 mb-8">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-3 text-white">
            <LayoutDashboard className="w-8 h-8 text-primary" />
            Дашборд Аналитики
          </h1>
          <p className="text-slate-400 text-sm mt-1">Аналитика проектов Redmine</p>
        </div>

        <div className="flex flex-wrap items-center gap-3 w-full xl:w-auto">
          {/* Project Selector */}
          <div className="flex items-center gap-2 bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 w-full md:w-auto shadow-sm">
            <Filter className="w-4 h-4 text-slate-500" />
            <select
              className="bg-transparent text-sm outline-none w-full text-slate-200"
              value={selectedProject != null ? String(selectedProject) : ""}
              onChange={(e) => handleProjectChange(e.target.value)}
            >
              <option value="" className="bg-slate-900">Все проекты</option>
              {projects.map(p => (
                <option 
                  key={p.redmine_id} 
                  value={String(p.redmine_id)} 
                  className="bg-slate-900"
                >
                  {p.name}
                </option>
              ))}
            </select>
          </div>

          {/* Period Selector */}
          <div className="flex items-center bg-slate-900 border border-slate-800 rounded-lg p-1 overflow-x-auto shadow-sm">
            {['week', 'month', 'quarter', 'year', 'custom'].map((p) => (
              <button
                key={p}
                onClick={() => handlePeriodChange(p)}
                className={`px-4 py-1.5 rounded-md text-xs font-medium transition-all whitespace-nowrap ${
                  period === p ? 'bg-primary text-white shadow-md' : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
                }`}
              >
                {p === 'week' ? 'Неделя' : 
                 p === 'month' ? 'Месяц' : 
                 p === 'quarter' ? 'Квартал' : 
                 p === 'year' ? 'Год' : 'Свой период'}
              </button>
            ))}
          </div>

          {/* Custom Date Pickers */}
          {period === 'custom' && (
            <motion.div 
              initial={{ opacity: 0, width: 0 }}
              animate={{ opacity: 1, width: 'auto' }}
              className="flex items-center gap-2 bg-slate-900 border border-slate-800 rounded-lg px-3 py-1.5"
            >
              <input 
                type="date" 
                className="bg-transparent text-sm outline-none text-slate-200 [color-scheme:dark]"
                value={customStart}
                onChange={e => setCustomStart(e.target.value)}
              />
              <span className="text-slate-500">-</span>
              <input 
                type="date" 
                className="bg-transparent text-sm outline-none text-slate-200 [color-scheme:dark]"
                value={customEnd}
                onChange={e => setCustomEnd(e.target.value)}
              />
              <button 
                onClick={handleCustomDateApply}
                className="ml-2 bg-primary/20 text-primary px-3 py-1 rounded-md text-xs hover:bg-primary/30 font-medium transition-colors"
              >
                Применить
              </button>
            </motion.div>
          )}

          <button
            onClick={() => fetchAllData(selectedProject)}
            className="p-2.5 bg-slate-900 border border-slate-800 rounded-lg hover:bg-slate-800 transition-colors shadow-sm"
          >
            <RefreshCw className={`w-4 h-4 text-slate-300 ${loading ? 'animate-spin text-primary' : ''}`} />
          </button>
        </div>
      </header>

      {error && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="bg-rose-500/10 border border-rose-500/50 rounded-xl p-4 mb-8 flex items-center gap-3 text-rose-400">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <p className="text-sm font-medium">{error}</p>
        </motion.div>
      )}

      {data ? (
        <motion.div variants={staggerContainer} initial="hidden" animate="visible" className="space-y-6">

          {/* Row 1: Health & Top Metrics */}
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
            <motion.div variants={fadeUp} className="lg:col-span-2 glass-card p-6 flex flex-col md:flex-row items-center gap-8 border-t-4 border-t-primary shadow-lg shadow-primary/5">
              <div className="w-full md:w-1/2">
                <h2 className="text-xl font-bold mb-2 flex items-center gap-2 text-white">
                  <Activity className="w-6 h-6 text-primary" />
                  Здоровье проекта
                </h2>
                <HealthGauge score={data.health_score?.score || 0} statusText={data.health_score?.status_text || ''} />
              </div>
              <div className="w-full md:w-1/2">
                <h3 className="text-sm font-medium text-slate-400 mb-3">Рекомендации и Факторы:</h3>
                <div className="space-y-3 max-h-48 overflow-y-auto pr-2 custom-scrollbar">
                  {data.health_score?.factors?.length > 0 && (
                    <ul className="space-y-2">
                      {data.health_score.factors.map((f, i) => (
                        <li key={i} className="text-xs flex items-start gap-2 text-rose-400 bg-rose-500/10 p-2 rounded-md">
                          <AlertCircle className="w-4 h-4 shrink-0" />
                          <span>{f}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                  <ul className="space-y-2">
                    {data.health_score?.recommendations?.map((rec, i) => (
                      <li key={i} className="text-xs flex items-start gap-2 text-emerald-300 bg-emerald-500/10 p-2 rounded-md">
                        <CheckCircle2 className="w-4 h-4 shrink-0" />
                        <span>{rec}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </motion.div>

            <motion.div variants={fadeUp} className="lg:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-6">
              <MetricCard
                title="Бэклог (Открыто)"
                value={backlog?.total || 0}
                icon={BarChart3}
                subtitle={`${backlogChange?.new_issues || 0} новых, ${backlogChange?.closed_issues || 0} закрыто`}
                trend={backlogChange?.change ? {
                  value: Math.abs(backlogChange.change),
                  label: 'задач за период',
                  isPercent: false,
                  isPositive: backlogChange.change < 0
                } : null}
                loading={loading}
              />
              <MetricCard
                title="На проверке (To Review)"
                value={toReviewData?.total_tasks || 0}
                icon={FileText}
                subtitle={`Распределено по ${toReviewData?.by_user?.length || 0} сотрудникам`}
                loading={loading}
                className="border-yellow-500/50 shadow-[0_0_15px_rgba(234,179,8,0.1)]"
              />
            </motion.div>
          </div>

          {/* Row 2: Hours Comparison & To Review Details */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Hours Comparison */}
            <motion.div variants={fadeUp} className="glass-card p-6 flex flex-col h-full">
              <div className="flex justify-between items-center mb-6">
                <h2 className="text-lg font-semibold flex items-center gap-2 text-white">
                  <Clock className="w-5 h-5 text-emerald-400" />
                  Часы: Требуемые vs Затраченные
                </h2>
              </div>
              {hoursChartData.length > 0 ? (
                <>
                  <div className="h-[300px] w-full mb-6">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={hoursChartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                      <XAxis dataKey="name" stroke="#64748b" fontSize={10} tick={{ fill: '#94a3b8' }} tickMargin={10} />
                      <YAxis stroke="#64748b" fontSize={10} tick={{ fill: '#94a3b8' }} />
                      <Tooltip
                        contentStyle={{ backgroundColor: 'rgba(15, 23, 42, 0.9)', border: '1px solid #334155', borderRadius: '8px' }}
                        itemStyle={{ fontSize: '12px' }}
                        formatter={(value) => [`${Number(value).toFixed(1)} ч`, '']}
                      />
                      <Legend wrapperStyle={{ paddingTop: '10px', fontSize: '12px' }} />
                      <Bar dataKey="Требуемые часы" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="Затраченные часы" fill="#10b981" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                {/* Detailed Project Hours Info */}
                <div className="space-y-3">
                  {hoursData?.projects?.map((project) => (
                    <div key={project.project_id} className="bg-slate-800/30 p-4 rounded-xl border border-slate-700/30">
                      <div className="flex items-center justify-between">
                        <span className="text-slate-200 font-medium">{project.project_name}</span>
                      </div>
                      <div className="flex flex-wrap gap-4 mt-2 text-sm">
                        <span className="flex items-center gap-2">
                          <span className="w-3 h-3 bg-blue-500 rounded-full"></span>
                          Требуемые часы: <span className="text-blue-400 font-semibold">{(project.expected_hours?.toFixed(1) ?? 0)} ч</span>
                        </span>
                        <span className="flex items-center gap-2">
                          <span className="w-3 h-3 bg-emerald-500 rounded-full"></span>
                          Затраченные часы: <span className="text-emerald-400 font-semibold">{(project.spent_hours?.toFixed(1) ?? 0)} ч</span>
                        </span>
                        <span className="flex items-center gap-2">
                          <span className="w-3 h-3 bg-amber-500 rounded-full"></span>
                          Оставшиеся часы: <span className="text-amber-400 font-semibold">{(Math.max(0, project.hours_remaining ?? 0)).toFixed(1)} ч</span>
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
                </>
              ) : (
                <div className="flex items-center justify-center h-[300px] text-slate-500">Нет данных по часам</div>
              )}
            </motion.div>

            {/* To Review Details */}
            <motion.div variants={fadeUp} className="glass-card p-6 flex flex-col h-full">
              <div className="flex justify-between items-center mb-6">
                <h2 className="text-lg font-semibold flex items-center gap-2 text-white">
                  <Users className="w-5 h-5 text-yellow-400" />
                  Кому на проверке
                </h2>
              </div>
              {toReviewData?.by_user?.length > 0 ? (
                <>
                  <div className="space-y-4 mb-6">
                    {toReviewData.by_user.map((user, i) => (
                      <div key={i} className="flex justify-between items-center text-sm bg-slate-800/30 p-4 rounded-xl border border-slate-700/30">
                        <span className="text-slate-200 font-medium truncate pr-4">{user.user}</span>
                        <span className="font-bold text-yellow-400 bg-yellow-500/10 px-3 py-1 rounded-full">{user.task_count}</span>
                      </div>
                    ))}
                  </div>
                  {/* Detailed Tasks List */}
                  {toReviewData?.tasks?.length > 0 && (
                    <div className="pt-4 border-t border-slate-700">
                      <h3 className="text-sm font-semibold text-slate-400 mb-3 flex items-center gap-2">
                        <FileText className="w-4 h-4" />
                        Список задач на проверке
                      </h3>
                      <div className="overflow-y-auto max-h-[200px] space-y-2">
                        {toReviewData.tasks.map((task, i) => (
                          <div key={task.id} className="bg-slate-800/30 border border-slate-700/30 p-3 rounded-lg hover:bg-slate-800/50 transition-colors">
                            <div className="flex justify-between items-start gap-2 mb-1">
                              <span className="text-slate-200 text-sm font-medium truncate flex-1">{task.subject}</span>
                              <span className={`px-2 py-0.5 rounded text-xs font-medium shrink-0 ${
                                task.priority === 'High' || task.priority === 'Высокий' 
                                  ? 'bg-rose-500/20 text-rose-300' 
                                  : task.priority === 'Medium' || task.priority === 'Средний'
                                  ? 'bg-yellow-500/20 text-yellow-300'
                                  : 'bg-emerald-500/20 text-emerald-300'
                              }`}>
                                {task.priority}
                              </span>
                            </div>
                            <div className="flex justify-between items-center text-xs text-slate-400">
                              <span className="truncate">Проект: {task.project}</span>
                              <span>Исполнитель: {task.assigned_to}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <div className="flex items-center justify-center flex-1 text-slate-500">Нет задач на проверке</div>
              )}
            </motion.div>
          </div>

          {/* Row 3: Time Tracking & Detailed by User */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Time Tracking */}
            <motion.div variants={fadeUp} className="glass-card p-6 flex flex-col h-full">
              <h2 className="text-lg font-semibold mb-6 flex items-center gap-2 text-white">
                <Clock className="w-5 h-5 text-sky-400" />
                Затраченное время
              </h2>

              <div className="grid grid-cols-2 gap-4 mb-6">
                <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 flex flex-col items-center justify-center">
                  <span className="text-sm text-slate-400 mb-1">Всего за период</span>
                  <span className="text-3xl font-bold text-sky-400">{timeTracking?.total_hours?.toFixed(1) || '0.0'}<span className="text-lg text-slate-500 ml-1">ч</span></span>
                </div>
                <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-4 flex flex-col items-center justify-center">
                  <span className="text-sm text-slate-400 mb-1">В среднем в день</span>
                  <span className="text-3xl font-bold text-white">{timeTracking?.avg_hours_per_day?.toFixed(1) || '0.0'}<span className="text-lg text-slate-500 ml-1">ч</span></span>
                </div>
              </div>

              <div className="flex-1 min-h-0 flex flex-col">
                <h3 className="text-sm font-medium text-slate-400 mb-3">Распределение по видам работ</h3>
                {Object.keys(timeTracking?.by_activity || {}).length > 0 ? (
                  <div className="h-[180px] w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={Object.entries(timeTracking.by_activity).map(([name, value]) => ({ name, value }))}
                          cx="50%"
                          cy="50%"
                          innerRadius={50}
                          outerRadius={75}
                          paddingAngle={3}
                          dataKey="value"
                        >
                          {Object.entries(timeTracking.by_activity).map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip
                          contentStyle={{ backgroundColor: 'rgba(15, 23, 42, 0.9)', border: '1px solid #334155', borderRadius: '8px' }}
                          itemStyle={{ fontSize: '12px' }}
                          formatter={(value) => [`${Number(value).toFixed(1)} ч`, 'Время']}
                        />
                        <Legend layout="vertical" verticalAlign="middle" align="right" wrapperStyle={{ fontSize: '12px', color: '#cbd5e1' }} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <div className="flex items-center justify-center flex-1 text-slate-500 text-sm">Нет записей времени за период</div>
                )}
              </div>
            </motion.div>

            {/* Detailed Time by User */}
            <motion.div variants={fadeUp} className="glass-card p-6 flex flex-col h-full">
              <div className="flex justify-between items-center mb-6">
                <h2 className="text-lg font-semibold flex items-center gap-2 text-white">
                  <Users className="w-5 h-5 text-sky-400" />
                  Затреканно время
                </h2>
              </div>

              {timeTracking?.user_detailed?.length > 0 ? (
                <>
                  <div className="h-[300px] w-full mb-6">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={timeTracking.user_detailed.slice(0, 8)} margin={{ top: 20, right: 10, left: -20, bottom: 20 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                        <XAxis dataKey="name" stroke="#64748b" fontSize={10} tickFormatter={(val) => val.split(' ')[0]} tick={{ fill: '#94a3b8' }} tickMargin={10} />
                        <YAxis stroke="#64748b" fontSize={10} tick={{ fill: '#94a3b8' }} />
                        <Tooltip
                          contentStyle={{ backgroundColor: 'rgba(15, 23, 42, 0.9)', border: '1px solid #334155', borderRadius: '8px', color: '#f8fafc', backdropFilter: 'blur(4px)' }}
                          itemStyle={{ fontSize: '12px' }}
                          cursor={{ fill: 'rgba(51, 65, 85, 0.4)' }}
                        />
                        <Legend wrapperStyle={{ paddingTop: '10px', fontSize: '12px' }} />
                        {Array.from(new Set(timeTracking.user_detailed.flatMap(u => Object.keys(u).filter(k => k !== 'name' && k !== 'total')))).map((activity, index) => (
                          <Bar key={activity} dataKey={activity} stackId="a" fill={COLORS[index % COLORS.length]} />
                        ))}
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  {/* Mobile-friendly textual summary */}
                  <div className="mt-4 space-y-2 lg:hidden">
                    {timeTracking.user_detailed.slice(0, 8).map((u, i) => (
                      <div key={i} className="flex flex-col text-sm bg-slate-800/30 p-3 rounded-lg border border-slate-700/30">
                        <div className="flex justify-between items-center mb-2">
                          <span className="text-slate-200 font-medium truncate">{u.name}</span>
                          <span className="text-sky-400 font-bold bg-sky-500/10 px-2 py-1 rounded-md shrink-0">{u.total} ч</span>
                        </div>
                        <div className="flex flex-wrap gap-2 text-[10px] text-slate-400">
                          {Object.entries(u).filter(([k]) => k !== 'name' && k !== 'total').map(([k, v]) => (
                            <span key={k} className="bg-slate-900/80 px-2 py-1 rounded">{k}: <span className="text-slate-300">{v}ч</span></span>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                  {/* Detailed Tasks Table */}
                  {timeTracking?.detailed_tasks?.length > 0 && (
                    <div className="mt-6 pt-4 border-t border-slate-700">
                      <h3 className="text-sm font-semibold text-slate-400 mb-3 flex items-center gap-2">
                        <FileText className="w-4 h-4" />
                        Детализация по задачам (ТОП-10 по затраченному времени)
                      </h3>
                      <div className="overflow-x-auto">
                        <table className="w-full text-sm">
                          <thead className="text-left text-slate-400 border-b border-slate-700">
                            <tr>
                              <th className="py-2 pr-4 font-medium">Задача</th>
                              <th className="py-2 pr-4 font-medium">Тип</th>
                              <th className="py-2 pr-4 font-medium">Приоритет</th>
                              <th className="py-2 font-medium text-right">Затрачено (ч)</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-800">
                            {timeTracking.detailed_tasks.slice(0, 10).map((task, i) => (
                              <tr key={task.id} className="hover:bg-slate-800/50 transition-colors">
                                <td className="py-2 pr-4 text-slate-200 truncate max-w-[300px]">
                                  {task.subject}
                                </td>
                                <td className="py-2 pr-4">
                                  <span className="bg-slate-800 text-slate-300 px-2 py-0.5 rounded text-xs">{task.tracker}</span>
                                </td>
                                <td className="py-2 pr-4">
                                  <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                                    task.priority === 'High' || task.priority === 'Высокий' 
                                      ? 'bg-rose-500/20 text-rose-300' 
                                      : task.priority === 'Medium' || task.priority === 'Средний'
                                      ? 'bg-yellow-500/20 text-yellow-300'
                                      : 'bg-emerald-500/20 text-emerald-300'
                                  }`}>
                                    {task.priority}
                                  </span>
                                </td>
                                <td className="py-2 text-right font-semibold text-emerald-400">
                                  {task.time_spent}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}
                </>
              ) : (
                <div className="flex items-center justify-center h-[300px] text-slate-500">Нет данных о списании времени</div>
              )}
            </motion.div>
          </div>

          {/* Row 4: Deadlines */}
          <div className="grid grid-cols-1 gap-6">
            <motion.div variants={fadeUp} className="glass-card p-6">
              <h2 className="text-lg font-semibold mb-4 flex items-center gap-2 text-white">
                <Clock className="w-5 h-5 text-emerald-500" />
                Исполнение сроков
              </h2>
              <div className="space-y-4">
                <div>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-slate-400">В срок ({deadlines?.on_time_completion?.on_time || 0})</span>
                    <span className="font-medium text-emerald-500">{deadlines?.on_time_completion?.on_time_percent?.toFixed(1) || 0}%</span>
                  </div>
                  <div className="w-full bg-slate-800 rounded-full h-2">
                    <div className="bg-emerald-500 h-2 rounded-full" style={{ width: `${deadlines?.on_time_completion?.on_time_percent || 0}%` }}></div>
                  </div>
                </div>
              </div>
            </motion.div>
          </div>

        </motion.div>
      ) : null}
    </div>
  );
}

export default App;
