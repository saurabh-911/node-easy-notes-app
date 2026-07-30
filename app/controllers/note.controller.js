const Note = require('../models/note.model.js');

const MAX_TAGS = 10;
const MAX_TAG_LENGTH = 50;
const MAX_SEARCH_LENGTH = 200;

function escapeRegex(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function normalizeTags(rawTags) {
    if (!Array.isArray(rawTags)) {
        return { error: 'Tags must be an array' };
    }

    const normalized = [];

    for (const tag of rawTags) {
        if (typeof tag !== 'string') {
            return { error: 'Each tag must be a non-empty string' };
        }

        const trimmed = tag.trim().toLowerCase();
        if (!trimmed) {
            return { error: 'Each tag must be a non-empty string' };
        }

        if (trimmed.length > MAX_TAG_LENGTH) {
            return { error: `Each tag must be at most ${MAX_TAG_LENGTH} characters` };
        }

        if (!normalized.includes(trimmed)) {
            normalized.push(trimmed);
        }
    }

    if (normalized.length > MAX_TAGS) {
        return { error: `A note can have at most ${MAX_TAGS} tags` };
    }

    return { tags: normalized };
}

function buildListFilter(query) {
    const filter = {};
    const conditions = [];

    if (query.tag !== undefined) {
        const rawTags = Array.isArray(query.tag) ? query.tag : [query.tag];
        const tags = rawTags
            .filter(tag => typeof tag === 'string')
            .map(tag => tag.trim().toLowerCase())
            .filter(Boolean);

        if (tags.length > 0) {
            conditions.push({ tags: { $in: tags } });
        }
    }

    if (query.q !== undefined && typeof query.q === 'string') {
        const trimmed = query.q.trim();
        if (trimmed) {
            const pattern = escapeRegex(trimmed);
            conditions.push({
                $or: [
                    { title: { $regex: pattern, $options: 'i' } },
                    { content: { $regex: pattern, $options: 'i' } }
                ]
            });
        }
    }

    if (conditions.length === 1) {
        return conditions[0];
    }

    if (conditions.length > 1) {
        return { $and: conditions };
    }

    return filter;
}

// Create and Save a new Note
exports.create = (req, res) => {
    if (!req.body.content) {
        return res.status(400).send({
            message: "Note content can not be empty"
        });
    }

    let tags = [];

    if (req.body.tags !== undefined) {
        const result = normalizeTags(req.body.tags);
        if (result.error) {
            return res.status(400).send({ message: result.error });
        }
        tags = result.tags;
    }

    const note = new Note({
        title: req.body.title || "Untitled Note",
        content: req.body.content,
        tags
    });

    note.save()
    .then(data => {
        res.send(data);
    }).catch(err => {
        console.error('Error creating Note:', err.message);
        res.status(500).send({
            message: "Some error occurred while creating the Note."
        });
    });
};

// Retrieve and return all notes from the database.
exports.findAll = (req, res) => {
    if (req.query.q !== undefined && typeof req.query.q === 'string' && req.query.q.trim().length > MAX_SEARCH_LENGTH) {
        return res.status(400).send({ message: "Search query must be at most " + MAX_SEARCH_LENGTH + " characters" });
    }

    const filterResult = buildListFilter(req.query);

    Note.find(filterResult)
    .then(notes => {
        res.send(notes);
    }).catch(err => {
        console.error('Error retrieving notes:', err.message);
        res.status(500).send({
            message: "Some error occurred while retrieving notes."
        });
    });
};

// Find a single note with a noteId
exports.findOne = (req, res) => {
    Note.findById(req.params.noteId)
    .then(note => {
        if (!note) {
            return res.status(404).send({
                message: "Note not found with id " + req.params.noteId
            });
        }
        const noteObj = note.toObject();
        if (!noteObj.tags) {
            noteObj.tags = [];
        }
        res.send(noteObj);
    }).catch(err => {
        console.error('Error retrieving note:', err.message);
        if (err.kind === 'ObjectId') {
            return res.status(404).send({
                message: "Note not found with id " + req.params.noteId
            });
        }
        return res.status(500).send({
            message: "Error retrieving note with id " + req.params.noteId
        });
    });
};

// Update a note identified by the noteId in the request
exports.update = (req, res) => {
    if (!req.body.content) {
        return res.status(400).send({
            message: "Note content can not be empty"
        });
    }

    const updateData = {
        content: req.body.content
    };

    if (req.body.title !== undefined) {
        updateData.title = req.body.title;
    }

    if (req.body.tags !== undefined) {
        const result = normalizeTags(req.body.tags);
        if (result.error) {
            return res.status(400).send({ message: result.error });
        }
        updateData.tags = result.tags;
    }

    Note.findByIdAndUpdate(req.params.noteId, updateData, { new: true })
    .then(note => {
        if (!note) {
            return res.status(404).send({
                message: "Note not found with id " + req.params.noteId
            });
        }
        res.send(note);
    }).catch(err => {
        console.error('Error updating note:', err.message);
        if (err.kind === 'ObjectId') {
            return res.status(404).send({
                message: "Note not found with id " + req.params.noteId
            });
        }
        return res.status(500).send({
            message: "Error updating note with id " + req.params.noteId
        });
    });
};

// Delete a note with the specified noteId in the request
exports.delete = (req, res) => {
    Note.findByIdAndDelete(req.params.noteId)
    .then(note => {
        if (!note) {
            return res.status(404).send({
                message: "Note not found with id " + req.params.noteId
            });
        }
        res.send({ message: "Note deleted successfully!" });
    }).catch(err => {
        console.error('Error deleting note:', err.message);
        if (err.kind === 'ObjectId' || err.name === 'NotFound') {
            return res.status(404).send({
                message: "Note not found with id " + req.params.noteId
            });
        }
        return res.status(500).send({
            message: "Could not delete note with id " + req.params.noteId
        });
    });
};
