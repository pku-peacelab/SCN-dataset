function main_NormCorre(INPUTPATH,OUTPUTPATH,opt)
    method_name = opt.method_motioncorrection;
    inputpath = []; outputpath = [];
    % 更新路径
    inputdatapath = INPUTPATH;
    inputName = Sortnat_Name(dir([inputdatapath,'/',opt.CellVideoFolderName,'*']));
    CellVideoName = inputName;
    Channels = inputName;
    CellVideoTemplate = opt.CellVideo_Template;
    % 更新inputpath和outputpath
    if size(CellVideoName,1)==1
        Channels_template_flag = 1;
        inputpath{1,1}=[INPUTPATH,'/',CellVideoName{1,1},'/',opt.collection.cellvideo];
        outputpath{1,1} = [OUTPUTPATH,'/',method_name,'/',CellVideoName{1,1},'/',opt.collection.processedvideo];
        if ~exist(outputpath{1,1})
            mkdir(outputpath{1,1});
        end
    else
        Channels_template_flag = zeros(size(Channels,1),1);
        for i=1:size(Channels,1)
            inputpath{i,1}=[INPUTPATH,'/',CellVideoName{i,1},'/',opt.collection.cellvideo];
            outputpath{i,1} = [OUTPUTPATH,'/',method_name,'/',Channels{i,1},'/',opt.collection.processedvideo];
            if ~exist(outputpath{i,1})
                mkdir(outputpath{i,1});
            end
            if strcmpi(CellVideoName{i,1},CellVideoTemplate)
                Channels_template_flag(i,1) = 1;
            end
        end
    end
    opt.Channels_template_flag = Channels_template_flag;
    if opt.methodtype == "nointerp_multichannels"
        video_alignment_nointerp_multichannels(inputpath,outputpath,opt);
    elseif opt.methodtype == "nointerp_betweentif"
        video_alignment_nointerp_betweentif(inputpath,outputpath,opt);
    elseif opt.methodtype == "nointerp_nonrigid"
        video_alignment_nointerp_nonrigid(inputpath,outputpath,opt);
    elseif opt.methodtype == "nointerp_singlechannel"
        video_alignment_nointerp_singlechannel(inputpath,outputpath,opt);
    else
        disp('motion correction...error');
        return
    end
end

