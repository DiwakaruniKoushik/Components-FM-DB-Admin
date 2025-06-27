import React, { useState, useEffect, useCallback, useRef } from 'react';
import './App.css';

const API_BASE_URL = 'https://strong-perception-production-2d26.up.railway.app/api';

// const API_BASE_URL = 'http://localhost:8000/api'; // Change this to your actual API base URL

// Modal components moved outside to prevent recreation
const ComponentTypeModal = React.memo(({ 
  editingComponent, 
  componentName, 
  componentDescription, 
  onComponentNameChange, 
  onComponentDescriptionChange, 
  onClose, 
  onSave 
}) => {
  const nameInputRef = useRef(null);
  
  // Focus the name input when modal opens
  useEffect(() => {
    if (nameInputRef.current) {
      nameInputRef.current.focus();
    }
  }, []);

  return (
    <div className="modal-overlay">
      <div className="modal">
        <div className="modal-header">
          <h3>{editingComponent ? 'Edit Component Type' : 'Add Component Type'}</h3>
          <button onClick={onClose} className="close-btn">×</button>
        </div>
        <div className="modal-body">
          <div className="form-group">
            <label>Type Name *</label>
            <input
              ref={nameInputRef}
              type="text"
              value={componentName}
              onChange={onComponentNameChange}
              placeholder="Enter component type name"
            />
          </div>
          <div className="form-group">
            <label>Description</label>
            <textarea
              value={componentDescription}
              onChange={onComponentDescriptionChange}
              placeholder="Enter description (optional)"
              rows="3"
            />
          </div>
        </div>
        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-cancel">Cancel</button>
          <button
            onClick={onSave}
            disabled={!componentName.trim()}
            className="btn btn-primary"
          >
            {editingComponent ? 'Update Component Type' : 'Add Component Type'}
          </button>
        </div>
      </div>
    </div>
  );
});

const FailureModeModal = React.memo(({ 
  editingFailureMode, 
  selectedComponentType, 
  failureModeName, 
  failureModeDescription, 
  onFailureModeNameChange, 
  onFailureModeDescriptionChange, 
  onClose, 
  onSave 
}) => {
  const nameInputRef = useRef(null);
  
  // Focus the name input when modal opens
  useEffect(() => {
    if (nameInputRef.current) {
      nameInputRef.current.focus();
    }
  }, []);

  return (
    <div className="modal-overlay">
      <div className="modal">
        <div className="modal-header">
          <h3>
            {editingFailureMode ? 'Edit Failure Mode' : `Add Failure Mode to ${selectedComponentType}`}
          </h3>
          <button onClick={onClose} className="close-btn">×</button>
        </div>
        <div className="modal-body">
          <div className="form-group">
            <label>Failure Mode Name *</label>
            <input
              ref={nameInputRef}
              type="text"
              value={failureModeName}
              onChange={onFailureModeNameChange}
              placeholder="Enter failure mode name"
            />
          </div>
          <div className="form-group">
            <label>Description</label>
            <textarea
              value={failureModeDescription}
              onChange={onFailureModeDescriptionChange}
              placeholder="Enter description (optional)"
              rows="3"
            />
          </div>
        </div>
        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-cancel">Cancel</button>
          <button
            onClick={onSave}
            disabled={!failureModeName.trim()}
            className="btn btn-success"
          >
            {editingFailureMode ? 'Update Failure Mode' : 'Add Failure Mode'}
          </button>
        </div>
      </div>
    </div>
  );
});

const CauseModal = React.memo(({ 
  editingCause, 
  failureModeName, 
  causeText, 
  onCauseTextChange, 
  onClose, 
  onSave 
}) => {
  const causeInputRef = useRef(null);
  
  // Focus the cause input when modal opens
  useEffect(() => {
    if (causeInputRef.current) {
      causeInputRef.current.focus();
    }
  }, []);

  return (
    <div className="modal-overlay">
      <div className="modal">
        <div className="modal-header">
          <h3>
            {editingCause ? 'Edit Cause' : `Add Cause to ${failureModeName}`}
          </h3>
          <button onClick={onClose} className="close-btn">×</button>
        </div>
        <div className="modal-body">
          <div className="form-group">
            <label>Cause *</label>
            <textarea
              ref={causeInputRef}
              value={causeText}
              onChange={onCauseTextChange}
              placeholder="Enter the cause of this failure mode"
              rows="4"
            />
          </div>
        </div>
        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-cancel">Cancel</button>
          <button
            onClick={onSave}
            disabled={!causeText.trim()}
            className="btn btn-warning"
          >
            {editingCause ? 'Update Cause' : 'Add Cause'}
          </button>
        </div>
      </div>
    </div>
  );
});

function App() {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showComponentModal, setShowComponentModal] = useState(false);
  const [showFailureModeModal, setShowFailureModeModal] = useState(false);
  const [selectedComponentType, setSelectedComponentType] = useState('');
  const [selectedComponentId, setSelectedComponentId] = useState(null);
  const [editingComponent, setEditingComponent] = useState(null);
  const [editingFailureMode, setEditingFailureMode] = useState(null);

  // Form states
  const [componentName, setComponentName] = useState('');
  const [componentDescription, setComponentDescription] = useState('');
  const [failureModeName, setFailureModeName] = useState('');
  const [failureModeDescription, setFailureModeDescription] = useState('');

  // Cause management states
  const [showCauseModal, setShowCauseModal] = useState(false);
  const [editingCause, setEditingCause] = useState(null);
  const [selectedFailureModeId, setSelectedFailureModeId] = useState(null);
  const [selectedFailureModeName, setSelectedFailureModeName] = useState('');
  const [causeText, setCauseText] = useState('');
  const [expandedFailureModes, setExpandedFailureModes] = useState(new Set());

  // Fetch dashboard data
  const fetchData = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/dashboard`);
      const dashboardData = await response.json();
      setData(dashboardData);
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Helper functions
  const resetForms = useCallback(() => {
    setComponentName('');
    setComponentDescription('');
    setFailureModeName('');
    setFailureModeDescription('');
    setCauseText('');
    setEditingComponent(null);
    setEditingFailureMode(null);
    setEditingCause(null);
    setSelectedFailureModeId(null);
    setSelectedFailureModeName('');
  }, []);

  const closeModals = useCallback(() => {
    setShowComponentModal(false);
    setShowFailureModeModal(false);
    setShowCauseModal(false);
    resetForms();
  }, [resetForms]);

  // Input handlers with useCallback to prevent unnecessary re-renders
  const handleComponentNameChange = useCallback((e) => {
    setComponentName(e.target.value);
  }, []);

  const handleComponentDescriptionChange = useCallback((e) => {
    setComponentDescription(e.target.value);
  }, []);

  const handleFailureModeNameChange = useCallback((e) => {
    setFailureModeName(e.target.value);
  }, []);

  const handleFailureModeDescriptionChange = useCallback((e) => {
    setFailureModeDescription(e.target.value);
  }, []);

  const handleCauseTextChange = useCallback((e) => {
    setCauseText(e.target.value);
  }, []);

  // Component CRUD operations
  const handleAddComponent = useCallback(async () => {
    if (!componentName.trim()) return;

    try {
      const response = await fetch(`${API_BASE_URL}/component-types`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          type_name: componentName.trim(),
          description: componentDescription.trim() || null,
        }),
      });

      if (response.ok) {
        await fetchData();
        closeModals();
      }
    } catch (error) {
      console.error('Error adding component:', error);
    }
  }, [componentName, componentDescription, fetchData, closeModals]);

  const handleEditComponent = useCallback((component) => {
    setEditingComponent(component);
    setComponentName(component.type_name);
    setComponentDescription(component.description || '');
    setShowComponentModal(true);
  }, []);

  const handleUpdateComponent = useCallback(async () => {
    if (!componentName.trim() || !editingComponent) return;

    try {
      const response = await fetch(`${API_BASE_URL}/component-types/${editingComponent.id}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          type_name: componentName.trim(),
          description: componentDescription.trim() || null,
        }),
      });

      if (response.ok) {
        await fetchData();
        closeModals();
      }
    } catch (error) {
      console.error('Error updating component:', error);
    }
  }, [componentName, componentDescription, editingComponent, fetchData, closeModals]);

  const handleDeleteComponent = useCallback(async (componentId) => {
    if (window.confirm('Are you sure you want to delete this component type and all its failure modes?')) {
      try {
        const response = await fetch(`${API_BASE_URL}/component-types/${componentId}`, {
          method: 'DELETE',
        });

        if (response.ok) {
          await fetchData();
        }
      } catch (error) {
        console.error('Error deleting component:', error);
      }
    }
  }, [fetchData]);

  // Failure Mode CRUD operations
  const handleAddFailureMode = useCallback(async () => {
    if (!failureModeName.trim() || !selectedComponentId) return;

    try {
      const response = await fetch(`${API_BASE_URL}/failure-modes`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          component_type_id: selectedComponentId,
          failure_mode_name: failureModeName.trim(),
          description: failureModeDescription.trim() || null,
        }),
      });

      if (response.ok) {
        await fetchData();
        closeModals();
      }
    } catch (error) {
      console.error('Error adding failure mode:', error);
    }
  }, [failureModeName, failureModeDescription, selectedComponentId, fetchData, closeModals]);

  const handleEditFailureMode = useCallback((failureMode, componentId) => {
    setEditingFailureMode(failureMode);
    setSelectedComponentId(componentId);
    setFailureModeName(failureMode.failure_mode_name);
    setFailureModeDescription(failureMode.description || '');
    setShowFailureModeModal(true);
  }, []);

  const handleUpdateFailureMode = useCallback(async () => {
    if (!failureModeName.trim() || !editingFailureMode || !selectedComponentId) return;

    try {
      const response = await fetch(`${API_BASE_URL}/failure-modes/${editingFailureMode.id}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          component_type_id: selectedComponentId,
          failure_mode_name: failureModeName.trim(),
          description: failureModeDescription.trim() || null,
        }),
      });

      if (response.ok) {
        await fetchData();
        closeModals();
      }
    } catch (error) {
      console.error('Error updating failure mode:', error);
    }
  }, [failureModeName, failureModeDescription, editingFailureMode, selectedComponentId, fetchData, closeModals]);

  const handleDeleteFailureMode = useCallback(async (failureModeId) => {
    if (window.confirm('Are you sure you want to delete this failure mode?')) {
      try {
        const response = await fetch(`${API_BASE_URL}/failure-modes/${failureModeId}`, {
          method: 'DELETE',
        });

        if (response.ok) {
          await fetchData();
        }
      } catch (error) {
        console.error('Error deleting failure mode:', error);
      }
    }
  }, [fetchData]);

  const openFailureModeModal = useCallback((componentType, componentId) => {
    setSelectedComponentType(componentType);
    setSelectedComponentId(componentId);
    setShowFailureModeModal(true);
  }, []);

  const openComponentModal = useCallback(() => {
    setShowComponentModal(true);
  }, []);

  // Cause CRUD operations
  const handleAddCause = useCallback(async () => {
    if (!causeText.trim() || !selectedFailureModeId) return;

    try {
      const response = await fetch(`${API_BASE_URL}/causes`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          failure_mode_id: selectedFailureModeId,
          cause: causeText.trim(),
        }),
      });

      if (response.ok) {
        await fetchData();
        closeModals();
      }
    } catch (error) {
      console.error('Error adding cause:', error);
    }
  }, [causeText, selectedFailureModeId, fetchData, closeModals]);

  const handleEditCause = useCallback((cause, failureModeName) => {
    setEditingCause(cause);
    setSelectedFailureModeId(cause.failure_mode_id);
    setSelectedFailureModeName(failureModeName);
    setCauseText(cause.cause);
    setShowCauseModal(true);
  }, []);

  const handleUpdateCause = useCallback(async () => {
    if (!causeText.trim() || !editingCause || !selectedFailureModeId) return;

    try {
      const response = await fetch(`${API_BASE_URL}/causes/${editingCause.id}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          failure_mode_id: selectedFailureModeId,
          cause: causeText.trim(),
        }),
      });

      if (response.ok) {
        await fetchData();
        closeModals();
      }
    } catch (error) {
      console.error('Error updating cause:', error);
    }
  }, [causeText, editingCause, selectedFailureModeId, fetchData, closeModals]);

  const handleDeleteCause = useCallback(async (causeId) => {
    if (window.confirm('Are you sure you want to delete this cause?')) {
      try {
        const response = await fetch(`${API_BASE_URL}/causes/${causeId}`, {
          method: 'DELETE',
        });

        if (response.ok) {
          await fetchData();
        }
      } catch (error) {
        console.error('Error deleting cause:', error);
      }
    }
  }, [fetchData]);

  const openCauseModal = useCallback((failureModeId, failureModeName) => {
    setSelectedFailureModeId(failureModeId);
    setSelectedFailureModeName(failureModeName);
    setShowCauseModal(true);
  }, []);

  // Toggle failure mode expansion
  const toggleFailureModeExpansion = useCallback((failureModeId) => {
    setExpandedFailureModes(prev => {
      const newSet = new Set(prev);
      if (newSet.has(failureModeId)) {
        newSet.delete(failureModeId);
      } else {
        newSet.add(failureModeId);
      }
      return newSet;
    });
  }, []);

  if (loading) {
    return <div className="loading">Loading...</div>;
  }

  return (
    <div className="app">
      {/* Header */}
      <div className="header">
        <div className="header-content">
          <div>
            <h1>Component & Failure Modes DB</h1>
            <p>Database Management System</p>
          </div>
          <button
            onClick={openComponentModal}
            className="btn btn-primary"
          >
            + Add Component Type
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className="main-content">
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Index</th>
                <th>Component Type</th>
                <th>Failure Modes</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.map((item, index) => (
                <tr key={item.id} className={item.failure_modes.length === 0 ? 'no-failure-modes' : ''}>
                  <td>
                    <div className="data-badge">
                      #{index + 1}
                    </div>
                  </td>
                  <td>
                    <div className="component-type" title={item.description}>
                      {item.type_name}
                    </div>
                  </td>
                  <td>
                    <div className="failure-modes">
                      {item.failure_modes.map((mode) => (
                        <div 
                          key={mode.id} 
                          className={`failure-mode-card${expandedFailureModes.has(mode.id) ? ' expanded' : ''}`}
                          onClick={(e) => {
                            // Only toggle if not clicking on an action button
                            if (!e.target.closest('.failure-mode-actions, .cause-actions, .add-cause-btn')) {
                              toggleFailureModeExpansion(mode.id);
                            }
                          }}
                        >
                          <div className="failure-mode-content">
                            <div className="failure-mode-name">{mode.failure_mode_name}</div>
                            <div className="failure-mode-actions">
                              <button
                                onClick={(e) => { e.stopPropagation(); handleEditFailureMode(mode, item.id); }}
                                className="action-btn edit-btn"
                              >
                                ✏
                              </button>
                              <button
                                onClick={(e) => { e.stopPropagation(); handleDeleteFailureMode(mode.id); }}
                                className="action-btn delete-btn"
                              >
                                🗑
                              </button>
                            </div>
                          </div>
                          
                          {/* Expanded causes section - below the failure mode content */}
                          {expandedFailureModes.has(mode.id) && (
                            <div className="causes-section" onClick={e => e.stopPropagation()}>
                              <div className="causes-header">
                                <h4>Causes ({mode.causes?.length || 0})</h4>
                                <button
                                  onClick={() => openCauseModal(mode.id, mode.failure_mode_name)}
                                  className="btn-link add-btn add-cause-btn"
                                >
                                  + Add cause
                                </button>
                              </div>
                              <div className="causes-list-simple">
                                {mode.causes && mode.causes.length > 0 ? (
                                  mode.causes.map((cause) => (
                                    <div key={cause.id} className="cause-item-simple">
                                      <span className="cause-text-simple">{cause.cause}</span>
                                      <div className="cause-actions-simple">
                                        <button
                                          onClick={() => handleEditCause(cause, mode.failure_mode_name)}
                                          className="action-btn edit-btn"
                                        >
                                          ✏
                                        </button>
                                        <button
                                          onClick={() => handleDeleteCause(cause.id)}
                                          className="action-btn delete-btn"
                                        >
                                          🗑
                                        </button>
                                      </div>
                                    </div>
                                  ))
                                ) : (
                                  <div className="no-causes">
                                    <p>No causes defined yet. Click "Add cause" to get started.</p>
                                  </div>
                                )}
                              </div>
                            </div>
                          )}
                        </div>
                      ))}
                      <div className="add-failure-mode">
                        <button
                          onClick={() => openFailureModeModal(item.type_name, item.id)}
                          className="btn-link add-btn"
                        >
                          + Add failure mode
                        </button>
                      </div>
                    </div>
                  </td>
                  <td>
                    <div className="component-actions">
                      <button
                        onClick={() => handleEditComponent(item)}
                        className="action-btn edit-btn"
                        title="Edit component type"
                      >
                        ✏
                      </button>
                      <button
                        onClick={() => handleDeleteComponent(item.id)}
                        className="action-btn delete-btn"
                        title="Delete component type"
                      >
                        🗑
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Modals */}
      {showComponentModal && <ComponentTypeModal 
        editingComponent={editingComponent} 
        componentName={componentName} 
        componentDescription={componentDescription} 
        onComponentNameChange={handleComponentNameChange} 
        onComponentDescriptionChange={handleComponentDescriptionChange} 
        onClose={closeModals} 
        onSave={editingComponent ? handleUpdateComponent : handleAddComponent} 
      />}
      {showFailureModeModal && <FailureModeModal 
        editingFailureMode={editingFailureMode} 
        selectedComponentType={selectedComponentType} 
        failureModeName={failureModeName} 
        failureModeDescription={failureModeDescription} 
        onFailureModeNameChange={handleFailureModeNameChange} 
        onFailureModeDescriptionChange={handleFailureModeDescriptionChange} 
        onClose={closeModals} 
        onSave={editingFailureMode ? handleUpdateFailureMode : handleAddFailureMode} 
      />}
      {showCauseModal && <CauseModal 
        editingCause={editingCause} 
        failureModeName={selectedFailureModeName} 
        causeText={causeText} 
        onCauseTextChange={handleCauseTextChange} 
        onClose={closeModals} 
        onSave={editingCause ? handleUpdateCause : handleAddCause} 
      />}
    </div>
  );
}

export default App;