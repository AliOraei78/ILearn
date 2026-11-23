using ILearn.Application.Academy;
using ILearn.Application.CodeRoom;
using ILearn.Application.Interviews;

namespace ILearn.Application.Curriculum;

public interface ICurriculum : IAcademyCatalog, ICodeRoomCatalog, IInterviewCatalog;
